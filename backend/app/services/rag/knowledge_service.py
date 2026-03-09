"""
Magari AiGENT Knowledge Service

Main orchestrator for RAG pipeline: ingest, query, manage documents.
"""

import os
import time
import uuid
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field

import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.config import settings
from app.models.knowledge_document import KnowledgeDocument, KnowledgeBrain, DocumentStatus
from app.models.document_chunk import DocumentChunk
from app.models.query_log import QueryLog
from .document_parser import document_parser
from .chunker import semantic_chunker
from .vector_store import vector_store
from .bm25_search import bm25_search
from .retriever import hybrid_retriever, RetrievedChunk

logger = structlog.get_logger(__name__)


@dataclass
class Citation:
    """A citation from the knowledge base."""
    document_id: str
    document_title: str
    chunk_id: str
    content_snippet: str
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    relevance_score: float = 0.0
    image_urls: Optional[List[str]] = None


@dataclass
class KnowledgeResponse:
    """Response from a knowledge query."""
    answer: str
    citations: List[Citation] = field(default_factory=list)
    brain_used: Optional[str] = None
    confidence: Optional[float] = None
    processing_time_ms: int = 0
    model: str = ""


class KnowledgeService:
    """Main orchestrator for RAG pipeline."""

    async def ingest_document(
        self,
        document: KnowledgeDocument,
        db: AsyncSession,
    ) -> KnowledgeDocument:
        """Parse, chunk, embed, and store a document."""
        from app.services.llm.llm_service import llm_service

        try:
            # 1. Update status to processing
            document.status = DocumentStatus.PROCESSING
            await db.commit()

            # 2. Parse
            parsed = await document_parser.parse(
                document.file_path,
                document.file_type,
                document_id=str(document.id),
            )
            document.page_count = parsed.page_count or len(parsed.sections)

            # 3. Update status to chunking
            document.status = DocumentStatus.CHUNKING
            await db.commit()

            # 4. Chunk
            chunks = semantic_chunker.chunk_document(parsed)

            # 5. Store chunks in DB
            db_chunks = []
            for chunk in chunks:
                db_chunk = DocumentChunk(
                    document_id=document.id,
                    content=chunk.content,
                    token_count=chunk.token_count,
                    chunk_index=chunk.chunk_index,
                    page_number=chunk.page_number,
                    section_title=chunk.section_title,
                    is_table=chunk.is_table,
                    table_data=chunk.table_data,
                    image_paths=chunk.image_paths,
                    embedding_id=str(uuid.uuid4()),
                )
                db.add(db_chunk)
                db_chunks.append(db_chunk)

            await db.flush()

            # 6. Update status to embedding
            document.status = DocumentStatus.EMBEDDING
            document.chunk_count = len(db_chunks)
            document.total_tokens = sum(c.token_count for c in chunks)
            await db.commit()

            # 7. Generate embeddings and store in vector store
            chunk_texts = [c.content for c in chunks]
            if chunk_texts:
                embeddings = await llm_service.embed_texts(chunk_texts)

                chunk_ids = [str(c.id) for c in db_chunks]
                metadatas = [
                    {
                        "document_id": str(document.id),
                        "document_title": document.title,
                        "brain": document.brain.value,
                        "page_number": c.page_number or 0,
                        "section_title": c.section_title or "",
                        "sensitivity": document.sensitivity.value,
                    }
                    for c in db_chunks
                ]

                vector_store.add_chunks(
                    ids=chunk_ids,
                    embeddings=embeddings,
                    documents=chunk_texts,
                    metadatas=metadatas,
                )

            # 8. Update status to ready
            document.status = DocumentStatus.READY
            from datetime import datetime, timezone
            document.processed_at = datetime.now(timezone.utc)
            await db.commit()

            # 9. Rebuild BM25 index with new chunks
            try:
                await self.rebuild_bm25_index(db)
            except Exception as bm25_err:
                logger.warning("bm25_rebuild_after_ingest_failed", error=str(bm25_err))

            logger.info(
                "document_ingested",
                document_id=str(document.id),
                chunks=len(db_chunks),
            )
            return document

        except Exception as e:
            document.status = DocumentStatus.ERROR
            document.processing_error = str(e)
            await db.commit()
            logger.error("document_ingestion_failed", error=str(e))
            raise

    async def query(
        self,
        query_text: str,
        brain: Optional[str] = None,
        user_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> KnowledgeResponse:
        """Query the knowledge base with RAG pipeline."""
        from app.services.llm.llm_service import llm_service

        start_time = time.time()

        # 1. Generate query embedding
        query_embedding = await llm_service.embed_text(query_text)

        # 2. Retrieve relevant chunks
        retrieved = await hybrid_retriever.retrieve(
            query=query_text,
            query_embedding=query_embedding,
            brain=brain,
        )
        # 3. Build context and citations
        context_chunks = [chunk.content for chunk in retrieved]

        # Look up image_paths from DB for retrieved chunks.
        # Also check adjacent chunks (±1 page) since catalog PDFs often
        # have product text on one page and the photo on the next.
        chunk_image_map: Dict[str, Optional[List[str]]] = {}
        if db and retrieved:
            chunk_ids = [uuid.UUID(c.chunk_id) for c in retrieved]
            # Direct lookup
            img_result = await db.execute(
                select(DocumentChunk.id, DocumentChunk.image_paths)
                .where(DocumentChunk.id.in_(chunk_ids))
            )
            for row in img_result.all():
                paths = row[1]
                if paths:
                    chunk_image_map[str(row[0])] = [
                        f"/static/documents/{p}" for p in paths
                    ]

            # For chunks still missing images, look at adjacent pages
            missing = [c for c in retrieved if c.chunk_id not in chunk_image_map]
            if missing:
                from sqlalchemy import or_, and_
                conditions = []
                for c in missing:
                    if c.page_number is not None:
                        conditions.append(
                            and_(
                                DocumentChunk.document_id == uuid.UUID(c.document_id),
                                DocumentChunk.page_number.in_([c.page_number - 1, c.page_number + 1]),
                                DocumentChunk.image_paths.isnot(None),
                            )
                        )
                if conditions:
                    adj_result = await db.execute(
                        select(
                            DocumentChunk.document_id,
                            DocumentChunk.page_number,
                            DocumentChunk.image_paths,
                        ).where(or_(*conditions))
                    )
                    # Build a lookup: (doc_id, page) -> paths
                    adj_map: Dict[str, Dict[int, List[str]]] = {}
                    for row in adj_result.all():
                        doc_key = str(row[0])
                        page = row[1]
                        paths = row[2]
                        if paths and page is not None:
                            adj_map.setdefault(doc_key, {})[page] = [
                                f"/static/documents/{p}" for p in paths
                            ]

                    for c in missing:
                        doc_pages = adj_map.get(c.document_id, {})
                        # Prefer next page, fallback to previous
                        imgs = (
                            doc_pages.get((c.page_number or 0) + 1)
                            or doc_pages.get((c.page_number or 0) - 1)
                        )
                        if imgs:
                            chunk_image_map[c.chunk_id] = imgs

        citations = [
            Citation(
                document_id=chunk.document_id,
                document_title=chunk.document_title or "",
                chunk_id=chunk.chunk_id,
                content_snippet=chunk.content[:200],
                page_number=chunk.page_number,
                section_title=chunk.section_title,
                relevance_score=chunk.score,
                image_urls=chunk_image_map.get(chunk.chunk_id),
            )
            for chunk in retrieved
        ]

        # 4. Generate grounded answer
        result = await llm_service.generate_answer(
            query=query_text,
            context_chunks=context_chunks,
            brain=brain,
        )

        # 5. Calculate confidence
        confidence = None
        if retrieved:
            confidence = sum(c.score for c in retrieved) / len(retrieved)

        processing_time_ms = int((time.time() - start_time) * 1000)

        # 6. Log query
        if db:
            query_log = QueryLog(
                query_text=query_text,
                query_brain=brain,
                chunks_retrieved=len(retrieved),
                response_confidence=confidence,
                response_time_ms=processing_time_ms,
                response_text=result["content"],
                citations={"citations": [{"doc": c.document_title, "score": c.relevance_score} for c in citations]},
                user_id=uuid.UUID(user_id) if user_id else None,
                conversation_id=uuid.UUID(conversation_id) if conversation_id else None,
            )
            db.add(query_log)
            await db.commit()

        return KnowledgeResponse(
            answer=result["content"],
            citations=citations,
            brain_used=brain or (retrieved[0].brain if retrieved else None),
            confidence=confidence,
            processing_time_ms=processing_time_ms,
            model=result.get("model", settings.OLLAMA_MODEL),
        )

    async def delete_document(self, document_id: str, db: AsyncSession) -> None:
        """Delete a document and its chunks."""
        # Delete from vector store
        vector_store.delete_document(document_id)

        # Delete from DB (cascades to chunks)
        result = await db.execute(
            select(KnowledgeDocument).where(KnowledgeDocument.id == uuid.UUID(document_id))
        )
        document = result.scalar_one_or_none()
        if document:
            await db.delete(document)
            await db.commit()
            logger.info("document_deleted", document_id=document_id)

    async def reprocess_document(self, document_id: str, db: AsyncSession) -> KnowledgeDocument:
        """Reprocess an existing document."""
        result = await db.execute(
            select(KnowledgeDocument).where(KnowledgeDocument.id == uuid.UUID(document_id))
        )
        document = result.scalar_one_or_none()
        if not document:
            raise ValueError(f"Document not found: {document_id}")

        # Delete existing chunks
        vector_store.delete_document(document_id)
        await db.execute(
            select(DocumentChunk).where(DocumentChunk.document_id == document.id)
        )

        # Re-ingest
        return await self.ingest_document(document, db)

    async def rebuild_bm25_index(self, db: AsyncSession) -> None:
        """Rebuild the BM25 index from all chunks."""
        result = await db.execute(
            select(
                DocumentChunk.id,
                DocumentChunk.content,
                KnowledgeDocument.brain,
                KnowledgeDocument.id.label("doc_id"),
                KnowledgeDocument.title.label("doc_title"),
                DocumentChunk.page_number,
                DocumentChunk.section_title,
            ).join(KnowledgeDocument)
            .where(KnowledgeDocument.status == DocumentStatus.READY)
        )
        rows = result.all()

        if rows:
            chunk_ids = [str(r[0]) for r in rows]
            chunk_contents = [r[1] for r in rows]
            chunk_metadata = [
                {
                    "brain": r[2].value if r[2] else None,
                    "document_id": str(r[3]) if r[3] else "",
                    "document_title": r[4] or "",
                    "page_number": r[5],
                    "section_title": r[6] or "",
                }
                for r in rows
            ]
            bm25_search.build_index(chunk_ids, chunk_contents, chunk_metadata)


knowledge_service = KnowledgeService()
