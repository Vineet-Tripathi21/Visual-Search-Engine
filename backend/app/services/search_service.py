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
        return self._enrich_and_rerank(raw_results, top_k, filters)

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
        return self._enrich_and_rerank(raw_results, top_k, filters)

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
    ) -> List[SearchResult]:
        """
        1. Look up products in DB.
        2. Apply optional category filter.
        3. Re-rank with category-match bonus + price relevance.
        4. Clamp scores to 0-100 %.
        5. Return top-k.
        """
        if not raw_results:
            return []

        product_ids = [pid for pid, _ in raw_results]
        score_map = {pid: score for pid, score in raw_results}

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

            # Category-match bonus (small nudge)
            cat_bonus = 0.0
            if dominant_category and product.category and product.category == dominant_category:
                cat_bonus = 0.02

            # Price-relevance bonus (closer to median → tiny boost)
            price_bonus = 0.0
            if median_price and product.price is not None and median_price > 0:
                price_diff_ratio = abs(product.price - median_price) / median_price
                price_bonus = max(0.0, 0.01 * (1 - price_diff_ratio))

            final_score = base_score + cat_bonus + price_bonus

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
