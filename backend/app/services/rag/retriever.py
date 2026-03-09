"""
Magari AiGENT Hybrid Retriever

Combines vector search + BM25 with re-ranking for optimal retrieval.
Pipeline: embed query -> vector search -> BM25 search -> merge/dedup -> re-rank -> filter -> return top 5
"""

from typing import List, Optional, Dict, Any
from dataclasses import dataclass

import structlog

from app.core.config import settings
from .vector_store import vector_store
from .bm25_search import bm25_search

logger = structlog.get_logger(__name__)


@dataclass
class RetrievedChunk:
    """A retrieved chunk with relevance scoring."""
    chunk_id: str
    document_id: str
    content: str
    score: float
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    document_title: Optional[str] = None
    brain: Optional[str] = None
    source: str = "hybrid"  # vector, bm25, or hybrid


class HybridRetriever:
    """Hybrid retrieval combining vector search and BM25."""

    def __init__(self):
        self.vector_weight = settings.VECTOR_WEIGHT
        self.bm25_weight = settings.BM25_WEIGHT
        self.top_k = settings.RAG_RERANK_TOP_K

    async def retrieve(
        self,
        query: str,
        query_embedding: List[float],
        brain: Optional[str] = None,
        top_k: Optional[int] = None,
        user_role: Optional[str] = None,
    ) -> List[RetrievedChunk]:
        """Run hybrid retrieval pipeline."""
        top_k = top_k or self.top_k
        fetch_k = top_k * 3

        # 1. Vector search
        vector_results = self._vector_search(query_embedding, fetch_k, brain)

        # 2. BM25 search
        bm25_results = self._bm25_search(query, fetch_k, brain)

        # 3. Content keyword search — always search by document content
        #    to catch exact keyword matches that vector similarity may miss
        keyword_results = self._keyword_content_search(query, fetch_k, brain)

        logger.info(
            "retrieval_sources",
            query=query[:80],
            vector_count=len(vector_results),
            bm25_count=len(bm25_results),
            keyword_count=len(keyword_results),
            bm25_ready=bm25_search.is_ready,
        )

        # 4. Merge and deduplicate
        merged = self._merge_results(vector_results, bm25_results, keyword_results)

        # 5. Re-rank using score fusion
        reranked = self._rerank(merged)

        logger.info(
            "retrieval_ranked",
            top_results=[(c.chunk_id[:8], round(c.score, 3), c.source, c.document_title) for c in reranked[:5]],
        )

        # 6. Return top results
        return reranked[:top_k]

    def _vector_search(
        self,
        query_embedding: List[float],
        top_k: int,
        brain: Optional[str] = None,
    ) -> List[RetrievedChunk]:
        """Search via ChromaDB vector store."""
        where = {"brain": brain} if brain else None

        try:
            results = vector_store.search(
                query_embedding=query_embedding,
                top_k=top_k,
                where=where,
            )
        except Exception as e:
            logger.warning("vector_search_failed", error=str(e))
            return []

        chunks = []
        if results and results.get("ids") and results["ids"][0]:
            ids = results["ids"][0]
            distances = results.get("distances", [[]])[0]
            documents = results.get("documents", [[]])[0]
            metadatas = results.get("metadatas", [[]])[0]

            for i, chunk_id in enumerate(ids):
                # ChromaDB returns distances; convert to similarity
                distance = distances[i] if i < len(distances) else 1.0
                score = max(0.0, 1.0 - distance)
                metadata = metadatas[i] if i < len(metadatas) else {}

                chunks.append(RetrievedChunk(
                    chunk_id=chunk_id,
                    document_id=metadata.get("document_id", ""),
                    content=documents[i] if i < len(documents) else "",
                    score=score,
                    page_number=metadata.get("page_number"),
                    section_title=metadata.get("section_title"),
                    document_title=metadata.get("document_title"),
                    brain=metadata.get("brain"),
                    source="vector",
                ))

        return chunks

    def _bm25_search(
        self,
        query: str,
        top_k: int,
        brain: Optional[str] = None,
    ) -> List[RetrievedChunk]:
        """Search via BM25 index."""
        if not bm25_search.is_ready:
            return []

        results = bm25_search.search(query, top_k=top_k, brain_filter=brain)

        chunks = []
        max_score = max((r.score for r in results), default=1.0)

        for result in results:
            normalized_score = result.score / max_score if max_score > 0 else 0
            metadata = result.metadata or {}
            chunks.append(RetrievedChunk(
                chunk_id=result.chunk_id,
                document_id=metadata.get("document_id", ""),
                content=result.content,
                score=normalized_score,
                page_number=metadata.get("page_number"),
                section_title=metadata.get("section_title"),
                document_title=metadata.get("document_title"),
                brain=metadata.get("brain"),
                source="bm25",
            ))

        return chunks

    def _keyword_content_search(
        self,
        query: str,
        top_k: int,
        brain: Optional[str] = None,
    ) -> List[RetrievedChunk]:
        """Search ChromaDB by document content containing query keywords.

        Scores chunks by how many distinct query keywords they match.
        Rare keywords (fewer hits) contribute more to relevance.
        """
        import re

        # Extract meaningful words (3+ chars) from query, preserve original case
        raw_words = re.findall(r'\b\w+\b', query)
        stop_words = {
            "what", "which", "where", "when", "how", "who", "whom", "whose",
            "the", "and", "for", "are", "was", "were", "been", "being",
            "with", "that", "this", "these", "those", "from", "into",
            "can", "you", "your", "our", "their", "its", "his", "her",
            "tell", "about", "does", "have", "has", "had", "having",
            "is", "it", "do", "did", "will", "would", "could", "should",
            "may", "might", "shall", "must", "need", "get", "got",
            "not", "but", "nor", "yet", "also", "just", "only",
            "more", "most", "much", "many", "some", "any", "all",
            "very", "too", "quite", "rather", "really", "still",
            "than", "then", "there", "here", "now", "well",
            "like", "know", "want", "make", "give", "use",
            "new", "one", "two", "way", "look", "come", "see",
        }
        keywords = [w for w in raw_words if len(w) >= 3 and w.lower() not in stop_words]

        if not keywords:
            return []

        try:
            where = {"brain": brain} if brain else None

            # Phase 1: Search for each keyword and track which chunks match which keywords
            chunk_keywords: Dict[str, int] = {}  # chunk_id -> keyword match count
            chunk_data: Dict[str, RetrievedChunk] = {}  # chunk_id -> chunk

            for keyword in keywords[:4]:
                case_variants = list(dict.fromkeys([keyword, keyword.title(), keyword.lower(), keyword.upper()]))
                for variant in case_variants:
                    results = vector_store.search_by_content(
                        keyword=variant,
                        top_k=top_k,
                        where=where,
                    )
                    if results and results.get("ids") and results["ids"][0]:
                        ids = results["ids"][0]
                        documents = results.get("documents", [[]])[0]
                        metadatas = results.get("metadatas", [[]])[0]
                        for i, chunk_id in enumerate(ids):
                            chunk_keywords[chunk_id] = chunk_keywords.get(chunk_id, 0) + 1
                            if chunk_id not in chunk_data:
                                metadata = metadatas[i] if i < len(metadatas) else {}
                                chunk_data[chunk_id] = RetrievedChunk(
                                    chunk_id=chunk_id,
                                    document_id=metadata.get("document_id", ""),
                                    content=documents[i] if i < len(documents) else "",
                                    score=0.0,  # Set below
                                    page_number=metadata.get("page_number"),
                                    section_title=metadata.get("section_title"),
                                    document_title=metadata.get("document_title"),
                                    brain=metadata.get("brain"),
                                    source="keyword",
                                )
                        break  # Found results with this variant

            # Phase 2: Score by keyword match count
            total_keywords = len(keywords[:4])
            for chunk_id, chunk in chunk_data.items():
                match_count = chunk_keywords.get(chunk_id, 0)
                # Base 0.65, +0.15 per keyword matched, capped at 1.0
                chunk.score = min(1.0, 0.65 + 0.15 * match_count)

            # Sort by score desc, return top results
            results_list = sorted(chunk_data.values(), key=lambda x: x.score, reverse=True)

            logger.debug(
                "keyword_search_results",
                total_keywords=total_keywords,
                chunks_found=len(results_list),
                top_scores=[(c.chunk_id[:8], c.score, chunk_keywords.get(c.chunk_id, 0)) for c in results_list[:5]],
            )

            return results_list[:top_k]
        except Exception as e:
            logger.warning("keyword_content_search_failed", error=str(e))
            return []

    def _merge_results(
        self,
        vector_results: List[RetrievedChunk],
        bm25_results: List[RetrievedChunk],
        keyword_results: Optional[List[RetrievedChunk]] = None,
    ) -> List[RetrievedChunk]:
        """Merge and deduplicate results with weighted scoring."""
        merged: Dict[str, RetrievedChunk] = {}

        # Add vector results
        for chunk in vector_results:
            key = chunk.chunk_id
            if key not in merged:
                chunk.score = chunk.score * self.vector_weight
                merged[key] = chunk
            else:
                merged[key].score += chunk.score * self.vector_weight

        # Add BM25 results
        for chunk in bm25_results:
            key = chunk.chunk_id
            if key not in merged:
                chunk.score = chunk.score * self.bm25_weight
                merged[key] = chunk
            else:
                merged[key].score += chunk.score * self.bm25_weight
                merged[key].source = "hybrid"

        # Add keyword content results (these have rich metadata from ChromaDB)
        if keyword_results:
            for chunk in keyword_results:
                key = chunk.chunk_id
                if key not in merged:
                    merged[key] = chunk
                else:
                    # Multi-source overlap: combine scores but never reduce below keyword score
                    # This ensures that being found by multiple sources always helps
                    boosted = merged[key].score + chunk.score * 0.4
                    merged[key].score = max(boosted, chunk.score)
                    merged[key].source = "hybrid"
                    # Enrich metadata from keyword result (BM25 results lack metadata)
                    existing = merged[key]
                    if not existing.document_id and chunk.document_id:
                        existing.document_id = chunk.document_id
                    if not existing.document_title and chunk.document_title:
                        existing.document_title = chunk.document_title
                    if existing.page_number is None and chunk.page_number is not None:
                        existing.page_number = chunk.page_number
                    if not existing.section_title and chunk.section_title:
                        existing.section_title = chunk.section_title
                    if not existing.brain and chunk.brain:
                        existing.brain = chunk.brain

        return list(merged.values())

    def _rerank(self, chunks: List[RetrievedChunk]) -> List[RetrievedChunk]:
        """Re-rank chunks by combined score."""
        chunks.sort(key=lambda x: x.score, reverse=True)
        return chunks


hybrid_retriever = HybridRetriever()
