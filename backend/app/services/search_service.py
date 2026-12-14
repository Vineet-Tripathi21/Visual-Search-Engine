"""
High-level search service that orchestrates CLIP + FAISS + database lookups.

Handles re-ranking, score formatting, and search-history persistence.
"""

import json
import logging
import re
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models import Product, SearchHistory
from app.schemas import ProductResponse, SearchResult
from app.services.clip_service import CLIPService
from app.services.faiss_service import FAISSService

logger = logging.getLogger(__name__)


def _stem(word: str) -> str:
    """Lightweight plural stemming: watches -> watch, accessories -> accessory."""
    if word.endswith("ies") and len(word) > 5:
        return word[:-3] + "y"
    if word.endswith("es") and len(word) > 4:
        return word[:-2]
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        return word[:-1]
    return word


def _words(text: Optional[str]) -> set:
    """Stemmed whole words of a text, so "car" matches "cars" but not "card"."""
    return {_stem(w) for w in re.findall(r"[a-z0-9]+", (text or "").lower())}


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
        return self._enrich_and_rerank(raw_results, top_k, filters, query_text=text, query_embedding=embedding)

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
        return self._enrich_and_rerank(raw_results, top_k, filters, query_text=text, query_embedding=embedding)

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
        query_embedding=None,
    ) -> List[SearchResult]:
        """
        1. Add products whose name/category/description contain a query word.
        2. Give every candidate its real CLIP similarity to the query.
        3. Apply optional category filter.
        4. Add keyword boosts, clamp to 0-100 %, return top-k.
        """
        product_ids = [pid for pid, _ in raw_results]
        score_map = {pid: score for pid, score in raw_results}

        query_words = {w for w in _words(query_text) if len(w) > 1}
        if query_words:
            from sqlalchemy import or_
            # ILIKE is a cheap superset (it matches inside words); whole-word check follows.
            like = [
                col.ilike(f"%{w}%")
                for w in query_words
                for col in (Product.name, Product.category, Product.description)
            ]
            candidates = self.db.query(Product).filter(or_(*like)).limit(200).all()
            keyword_ids = [
                p.id for p in candidates
                if query_words & (_words(p.name) | _words(p.category) | _words(p.description))
                and p.id not in score_map
            ]
            # Score keyword-only matches with the same CLIP similarity as FAISS hits.
            # Products with no vector in the index get 0.
            if keyword_ids and query_embedding is not None:
                score_map.update(self.faiss.score_ids(query_embedding, keyword_ids))
            product_ids.extend(keyword_ids)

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

        scored: List[SearchResult] = []
        for pid in product_ids:
            product = product_map.get(pid)
            if product is None:
                continue

            base_score = score_map.get(pid, 0.0)

            # Keyword / Lexical boost (whole words only)
            keyword_boost = 0.0
            if query_words:
                if product.category:
                    if query_text.strip().lower() == product.category.lower():
                        keyword_boost += 0.30
                    else:
                        cat_matches = len(query_words & _words(product.category))
                        keyword_boost += 0.25 * (cat_matches / len(query_words))
                name_matches = len(query_words & _words(product.name))
                keyword_boost += 0.15 * (name_matches / len(query_words))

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
