"""
Magari AiGENT BM25 Search

BM25Okapi index for keyword-based retrieval.
"""

from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass
import re

import structlog
from rank_bm25 import BM25Okapi

logger = structlog.get_logger(__name__)


@dataclass
class BM25Result:
    """A BM25 search result."""
    chunk_id: str
    score: float
    content: str
    metadata: Optional[Dict[str, Any]] = None


class BM25Search:
    """BM25 keyword search over document chunks."""

    def __init__(self):
        self._index: Optional[BM25Okapi] = None
        self._chunk_ids: List[str] = []
        self._chunk_contents: List[str] = []
        self._chunk_metadata: List[Dict[str, Any]] = []
        self._tokenized_corpus: List[List[str]] = []

    def build_index(
        self,
        chunk_ids: List[str],
        chunk_contents: List[str],
        chunk_metadata: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        """Build BM25 index from chunks."""
        self._chunk_ids = chunk_ids
        self._chunk_contents = chunk_contents
        self._chunk_metadata = chunk_metadata or [{} for _ in chunk_ids]
        self._tokenized_corpus = [self._tokenize(text) for text in chunk_contents]
        self._index = BM25Okapi(self._tokenized_corpus)
        logger.info("bm25_index_built", num_chunks=len(chunk_ids))

    def search(
        self,
        query: str,
        top_k: int = 10,
        brain_filter: Optional[str] = None,
    ) -> List[BM25Result]:
        """Search the BM25 index."""
        if not self._index or not self._chunk_ids:
            return []

        tokenized_query = self._tokenize(query)
        scores = self._index.get_scores(tokenized_query)

        # Build results with scores
        results = []
        for i, score in enumerate(scores):
            if score <= 0:
                continue
            if brain_filter and self._chunk_metadata[i].get("brain") != brain_filter:
                continue
            results.append(BM25Result(
                chunk_id=self._chunk_ids[i],
                score=float(score),
                content=self._chunk_contents[i],
                metadata=self._chunk_metadata[i] if i < len(self._chunk_metadata) else None,
            ))

        # Sort by score descending and take top_k
        results.sort(key=lambda x: x.score, reverse=True)
        return results[:top_k]

    def rebuild_index(
        self,
        chunk_ids: List[str],
        chunk_contents: List[str],
        chunk_metadata: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        """Rebuild the entire index."""
        self.build_index(chunk_ids, chunk_contents, chunk_metadata)

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        """Simple tokenization: lowercase, split on non-alphanumeric."""
        text = text.lower()
        tokens = re.findall(r'\b\w+\b', text)
        # Remove single-char tokens only (keep 2+ char for product names etc.)
        return [t for t in tokens if len(t) > 1]

    @property
    def is_ready(self) -> bool:
        return self._index is not None and len(self._chunk_ids) > 0


bm25_search = BM25Search()
