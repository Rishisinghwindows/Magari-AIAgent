"""
Magari AiGENT Vector Store

ChromaDB persistent client with cosine similarity for RAG retrieval.
"""

from typing import List, Optional, Dict, Any

import structlog
import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import settings

logger = structlog.get_logger(__name__)


class VectorStore:
    """ChromaDB vector store wrapper."""

    def __init__(self):
        self._client = None
        self._collection = None

    @property
    def client(self) -> chromadb.ClientAPI:
        if self._client is None:
            self._client = chromadb.PersistentClient(
                path=settings.CHROMADB_PERSIST_DIR,
                settings=ChromaSettings(anonymized_telemetry=False),
            )
        return self._client

    @property
    def collection(self) -> chromadb.Collection:
        if self._collection is None:
            self._collection = self.client.get_or_create_collection(
                name=settings.CHROMADB_COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    def add_chunks(
        self,
        ids: List[str],
        embeddings: List[List[float]],
        documents: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        """Add chunks with embeddings to the vector store."""
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
        logger.info("chunks_added_to_vector_store", count=len(ids))

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 10,
        where: Optional[Dict[str, Any]] = None,
        where_document: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Search for similar chunks."""
        kwargs: Dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": top_k,
        }
        if where:
            kwargs["where"] = where
        if where_document:
            kwargs["where_document"] = where_document

        results = self.collection.query(**kwargs)
        return results

    def search_by_content(
        self,
        keyword: str,
        top_k: int = 10,
        where: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Search chunks by document content containing a keyword."""
        try:
            kwargs: Dict[str, Any] = {
                "where_document": {"$contains": keyword},
                "limit": top_k,
                "include": ["documents", "metadatas"],
            }
            if where:
                kwargs["where"] = where

            results = self.collection.get(**kwargs)
            # Wrap in nested lists to match query() response format
            return {
                "ids": [results.get("ids", [])],
                "documents": [results.get("documents", [])],
                "metadatas": [results.get("metadatas", [])],
            }
        except Exception as e:
            logger.warning("content_search_failed", error=str(e), keyword=keyword)
            return {"ids": [[]], "documents": [[]], "metadatas": [[]]}

    def delete_document(self, document_id: str) -> None:
        """Delete all chunks for a document."""
        self.collection.delete(
            where={"document_id": document_id}
        )
        logger.info("document_deleted_from_vector_store", document_id=document_id)

    def get_collection_stats(self) -> Dict[str, Any]:
        """Get collection statistics."""
        count = self.collection.count()
        return {
            "collection_name": settings.CHROMADB_COLLECTION_NAME,
            "total_chunks": count,
        }


vector_store = VectorStore()
