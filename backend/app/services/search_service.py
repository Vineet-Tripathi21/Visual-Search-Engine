"""
High-level search service that orchestrates CLIP + FAISS + database lookups.

Handles re-ranking, score formatting, and search-history persistence.
"""

import json
import logging
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models import Product, SearchHistory
from app.schemas import ProductResponse, SearchResult
from app.services.clip_service import CLIPService
from app.services.faiss_service import FAISSService

logger = logging.getLogger(__name__)


class SearchService:
    """Facade that combines CLIP encoding, FAISS retrieval, and DB enrichment."""

    def __init__(
        self,
        clip_service: CLIPService,
        faiss_service: FAISSService,
        db: Session,
    ) -> None:
        self.clip = clip_service
        self.faiss = faiss_service
        self.db = db

    # ------------------------------------------------------------------
    # Public search methods
    # ------------------------------------------------------------------

    def search_by_image(
        self,
        image_path: str,
        top_k: int = 10,
        filters: Optional[Dict[str, str]] = None,
    ) -> List[SearchResult]:
        """
        Perform a visual search using an uploaded image.

        Parameters
        ----------
        image_path : str
            Path to the uploaded image on disk.
        top_k : int
            Number of results to return.
        filters : dict, optional
            Additional filters such as ``{"category": "Shoes"}``.

        Returns
        -------
        list[SearchResult]
        """
        embedding = self.clip.encode_image(image_path)
        raw_results = self.faiss.search(embedding, top_k=top_k * 5)
        return self._enrich_and_rerank(raw_results, top_k, filters)

    def search_multimodal(
        self,
        image_path: str,
        text: str,
        image_weight: float = 0.7,
        top_k: int = 10,
        filters: Optional[Dict[str, str]] = None,
    ) -> List[SearchResult]:
        """
        Blended image + text search.

        Parameters
        ----------
        image_path : str
        text : str
        image_weight : float
        top_k : int
        filters : dict, optional

        Returns
        -------
        list[SearchResult]
        """
        embedding = self.clip.encode_multimodal(image_path, text, image_weight)
        raw_results = self.faiss.search(embedding, top_k=top_k * 5)
        return self._enrich_and_rerank(raw_results, top_k, filters, query_text=text)

    def search_by_text(
        self,
        text: str,
        top_k: int = 10,
        filters: Optional[Dict[str, str]] = None,
    ) -> List[SearchResult]:
        """
        Perform a text-only search.

        Parameters
        ----------
        text : str
            Description of the product to search for.
        top_k : int
            Number of results to return.
        filters : dict, optional
            Additional filters such as ``{"category": "Shoes"}``.

        Returns
        -------
        list[SearchResult]
        """
        embedding = self.clip.encode_text(text)
        raw_results = self.faiss.search(embedding, top_k=top_k * 5)
        return self._enrich_and_rerank(raw_results, top_k, filters, query_text=text)

    def find_similar_products(
        self,
        product_id: int,
        top_k: int = 10,
    ) -> List[SearchResult]:
        """
        Find products visually similar to an existing catalog product.

        Encodes the product's stored image_url (or a placeholder) and
        runs a FAISS search, then drops the query product from results.
        """
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if product is None:
            return []

        if not product.image_url:
            logger.warning("Product %d has no image_url – cannot find similar.", product_id)
            return []

        embedding = self.clip.encode_image(product.image_url)
        raw_results = self.faiss.search(embedding, top_k=(top_k + 1) * 5)

        # Remove the query product itself from results
        raw_results = [(pid, score) for pid, score in raw_results if pid != product_id]
        return self._enrich_and_rerank(raw_results, top_k)

    # ------------------------------------------------------------------
    # Search-history persistence
    # ------------------------------------------------------------------

    def save_search_history(
        self,
        search_type: str,
        results: List[SearchResult],
        query_text: Optional[str] = None,
        uploaded_image_path: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> int:
        """Persist a search event and return its ID."""
        result_ids = [r.product.id for r in results]
        scores = [round(r.similarity_score, 2) for r in results]

        record = SearchHistory(
            session_id=session_id or "",
            search_type=search_type,
            query_text=query_text,
            uploaded_image_path=uploaded_image_path,
            result_ids=json.dumps(result_ids),
            similarity_scores=json.dumps(scores),
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record.id

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _enrich_and_rerank(
        self,
        raw_results: List[tuple],
        top_k: int,
        filters: Optional[Dict[str, str]] = None,
        query_text: Optional[str] = None,
    ) -> List[SearchResult]:
        """
        1. Look up products in DB.
        2. Apply optional category filter.
        3. Re-rank with category-match bonus + price relevance.
        4. Clamp scores to 0-100 %.
        5. Return top-k.
        """
        if not raw_results and not query_text:
            return []

        product_ids = [pid for pid, _ in raw_results]
        score_map = {pid: score for pid, score in raw_results}

        # If query_text is provided, load keyword matches from the database
        stemmed_tokens = []
        if query_text:
            tokens = [t.strip().lower() for t in query_text.split() if len(t.strip()) > 1]
            for t in tokens:
                if t.endswith("ies") and len(t) > 5:
                    stemmed_tokens.append(t[:-3] + "y")
                elif t.endswith("es") and len(t) > 4:
                    stemmed_tokens.append(t[:-2])
                elif t.endswith("s") and not t.endswith("ss") and len(t) > 3:
                    stemmed_tokens.append(t[:-1])
                else:
                    stemmed_tokens.append(t)

            if stemmed_tokens:
                from sqlalchemy import or_
                name_filters = [Product.name.ilike(f"%{t}%") for t in stemmed_tokens]
                cat_filters = [Product.category.ilike(f"%{t}%") for t in stemmed_tokens]
                desc_filters = [Product.description.ilike(f"%{t}%") for t in stemmed_tokens]

                keyword_results = (
                    self.db.query(Product.id)
                    .filter(or_(*name_filters, *cat_filters, *desc_filters))
                    .limit(200)
                    .all()
                )
                keyword_ids = {pid[0] for pid in keyword_results}

                # Merge keyword matching IDs
                for kid in keyword_ids:
                    if kid not in score_map:
                        product_ids.append(kid)
                        score_map[kid] = 0.20  # default baseline semantic score

        if not product_ids:
            return []

        products = (
            self.db.query(Product)
            .filter(Product.id.in_(product_ids))
            .all()
        )
        product_map = {p.id: p for p in products}

        # Apply optional filter
        if filters and "category" in filters:
            target_cat = filters["category"].lower()
            product_map = {
                pid: p
                for pid, p in product_map.items()
                if p.category and p.category.lower() == target_cat
            }

        # Re-rank -------------------------------------------------------
        # Determine dominant category among top candidates for bonus
        categories = [
            product_map[pid].category
            for pid in product_ids
            if pid in product_map and product_map[pid].category
        ]
        dominant_category = max(set(categories), key=categories.count) if categories else None

        # Collect median price for price-relevance component
        prices = [
            product_map[pid].price
            for pid in product_ids
            if pid in product_map and product_map[pid].price is not None
        ]
        median_price = sorted(prices)[len(prices) // 2] if prices else None

        scored: List[SearchResult] = []
        for pid in product_ids:
            product = product_map.get(pid)
            if product is None:
                continue

            base_score = score_map.get(pid, 0.0)

            # Keyword / Lexical boost
            keyword_boost = 0.0
            if query_text and stemmed_tokens:
                # 1. Exact/Partial category match
                if product.category:
                    cat_lower = product.category.lower()
                    if query_text.lower() == cat_lower:
                        keyword_boost += 0.30
                    else:
                        cat_matches = sum(1 for t in stemmed_tokens if t in cat_lower)
                        keyword_boost += 0.25 * (cat_matches / len(stemmed_tokens))

                # 2. Name token match
                if product.name:
                    name_lower = product.name.lower()
                    name_matches = sum(1 for t in stemmed_tokens if t in name_lower)
                    keyword_boost += 0.15 * (name_matches / len(stemmed_tokens))

            final_score = base_score + keyword_boost

            # Convert to percentage clamped 0-100
            pct = max(0.0, min(100.0, final_score * 100))

            scored.append(
                SearchResult(
                    product=ProductResponse.model_validate(product),
                    similarity_score=round(pct, 2),
                )
            )

        # Sort descending and take top_k
        scored.sort(key=lambda r: r.similarity_score, reverse=True)
        return scored[:top_k]
