"""
FAISS index service – manages vector storage and similarity search.

Uses IndexIDMap wrapping IndexFlatIP so cosine similarity works on
L2-normalised vectors, and product IDs are mapped directly into the index.
"""

import logging
import os
from pathlib import Path
from typing import List, Optional, Tuple

import faiss
import numpy as np

logger = logging.getLogger(__name__)

EMBEDDING_DIM = 512


class FAISSService:
    """Singleton service that owns the in-memory FAISS index."""

    _instance: Optional["FAISSService"] = None

    def __new__(cls) -> "FAISSService":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._index: Optional[faiss.IndexIDMap] = None
        self._initialized = True

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def is_ready(self) -> bool:
        """Return True when the index exists and contains at least one vector."""
        return self._index is not None and self._index.ntotal > 0

    @property
    def total_vectors(self) -> int:
        if self._index is None:
            return 0
        return self._index.ntotal

    # ------------------------------------------------------------------
    # Index lifecycle
    # ------------------------------------------------------------------

    def build_index(self, embeddings: np.ndarray, ids: np.ndarray) -> None:
        """
        Build a brand-new index from a matrix of embeddings and their IDs.

        Parameters
        ----------
        embeddings : np.ndarray, shape (N, 512), float32, L2-normalised
        ids : np.ndarray, shape (N,), int64
        """
        if embeddings.ndim != 2 or embeddings.shape[1] != EMBEDDING_DIM:
            raise ValueError(f"Expected embeddings with shape (N, {EMBEDDING_DIM}), got {embeddings.shape}")

        embeddings = np.ascontiguousarray(embeddings, dtype=np.float32)
        ids = np.ascontiguousarray(ids, dtype=np.int64)

        base_index = faiss.IndexFlatIP(EMBEDDING_DIM)
        self._index = faiss.IndexIDMap(base_index)
        self._index.add_with_ids(embeddings, ids)
        logger.info("FAISS index built with %d vectors.", self._index.ntotal)

    def search(self, query_vector: np.ndarray, top_k: int = 50) -> List[Tuple[int, float]]:
        """
        Search the index and return ``(product_id, similarity_score)`` pairs.

        Parameters
        ----------
        query_vector : np.ndarray, shape (512,) or (1, 512)
        top_k : int

        Returns
        -------
        list of (int, float)
        """
        if self._index is None or self._index.ntotal == 0:
            logger.warning("FAISS index is empty or not loaded – returning no results.")
            return []

        query_vector = np.ascontiguousarray(
            query_vector.reshape(1, -1), dtype=np.float32
        )
        actual_k = min(top_k, self._index.ntotal)
        scores, ids = self._index.search(query_vector, actual_k)

        results: List[Tuple[int, float]] = []
        for score, pid in zip(scores[0], ids[0]):
            if pid == -1:
                continue
            results.append((int(pid), float(score)))
        return results

    def score_ids(self, query_vector: np.ndarray, product_ids: List[int]) -> dict:
        """
        Return ``{product_id: similarity}`` for just these IDs.

        Products that have no vector in the index are left out.
        """
        if self._index is None or self._index.ntotal == 0 or not product_ids:
            return {}
        query_vector = np.ascontiguousarray(query_vector.reshape(1, -1), dtype=np.float32)
        selector = faiss.IDSelectorBatch(np.array(product_ids, dtype=np.int64))
        params = faiss.SearchParameters(sel=selector)
        scores, ids = self._index.search(query_vector, len(product_ids), params=params)
        return {int(pid): float(s) for s, pid in zip(scores[0], ids[0]) if pid != -1}

    def ids(self) -> set:
        """Product IDs that already have a vector."""
        if self._index is None:
            return set()
        return set(faiss.vector_to_array(self._index.id_map).tolist())

    def get_vector(self, product_id: int) -> Optional[np.ndarray]:
        """The stored embedding of a product, or None if it has no vector."""
        if self._index is None:
            return None
        pos = np.flatnonzero(faiss.vector_to_array(self._index.id_map) == product_id)
        return self._index.index.reconstruct(int(pos[0])) if len(pos) else None

    def add_vectors(self, embeddings: np.ndarray, ids: np.ndarray) -> None:
        """Add a batch of vectors, creating the index if needed."""
        if self._index is None:
            self._index = faiss.IndexIDMap(faiss.IndexFlatIP(EMBEDDING_DIM))
        self._index.add_with_ids(
            np.ascontiguousarray(embeddings, dtype=np.float32),
            np.ascontiguousarray(ids, dtype=np.int64),
        )

    def add_vector(self, embedding: np.ndarray, product_id: int) -> None:
        """Add a single vector to the existing index."""
        if self._index is None:
            base_index = faiss.IndexFlatIP(EMBEDDING_DIM)
            self._index = faiss.IndexIDMap(base_index)

        embedding = np.ascontiguousarray(
            embedding.reshape(1, -1), dtype=np.float32
        )
        ids = np.array([product_id], dtype=np.int64)
        self._index.add_with_ids(embedding, ids)
        logger.info("Added vector for product_id=%d. Total: %d", product_id, self._index.ntotal)

    def remove_vector(self, product_id: int) -> None:
        """
        Remove a vector by product ID.

        FAISS IndexIDMap supports ``remove_ids`` via an IDSelectorBatch.
        """
        if self._index is None:
            return
        id_selector = faiss.IDSelectorBatch(np.array([product_id], dtype=np.int64))
        removed = self._index.remove_ids(id_selector)
        logger.info("Removed %d vector(s) for product_id=%d.", removed, product_id)

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def save_index(self, path: str) -> None:
        """Serialise the current index to disk."""
        if self._index is None:
            raise RuntimeError("No index to save.")
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        faiss.write_index(self._index, path)
        logger.info("FAISS index saved to '%s' (%d vectors).", path, self._index.ntotal)

    def load_index(self, path: str) -> bool:
        """
        Load an index from disk.

        Returns True if the file existed and was loaded, False otherwise.
        """
        if not os.path.isfile(path):
            logger.warning("FAISS index file not found at '%s'.", path)
            return False
        self._index = faiss.read_index(path)
        logger.info("FAISS index loaded from '%s' (%d vectors).", path, self._index.ntotal)
        return True
