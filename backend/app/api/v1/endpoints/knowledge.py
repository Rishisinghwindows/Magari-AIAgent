"""
Magari AiGENT Knowledge Management Endpoints
"""

import os
import uuid
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.config import settings
from app.db.session import get_db
from app.models.user import User
from app.models.knowledge_document import KnowledgeDocument, KnowledgeBrain, DocumentSensitivity, DocumentStatus
from app.models.document_chunk import DocumentChunk
from app.models.query_log import QueryLog
from app.api.v1.deps import get_current_active_user, require_admin, require_leadership
from app.schemas.knowledge import (
    DocumentUploadResponse, DocumentResponse, DocumentListResponse,
    BrainStatsResponse, BrainListResponse,
    ChunkResponse, ChunkListResponse,
)

router = APIRouter()


@router.post("/documents/upload", response_model=DocumentUploadResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(...),
    brain: str = Form(...),
    description: Optional[str] = Form(None),
    sensitivity: str = Form("internal"),
    images: List[UploadFile] = File(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload and ingest a document into the knowledge base."""
    # Validate brain
    try:
        brain_enum = KnowledgeBrain(brain)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid brain: {brain}")

    # Validate sensitivity
    try:
        sensitivity_enum = DocumentSensitivity(sensitivity)
    except ValueError:
        sensitivity_enum = DocumentSensitivity.INTERNAL

    # Validate file type
    file_ext = os.path.splitext(file.filename or "")[1].lower().lstrip(".")
    allowed_types = {"pdf", "docx", "xlsx", "csv", "txt", "json"}
    if file_ext not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file_ext}. Allowed: {allowed_types}",
        )

    # Save file
    doc_id = uuid.uuid4()
    store_dir = os.path.join(settings.DOCUMENT_STORE_DIR, str(doc_id))
    os.makedirs(store_dir, exist_ok=True)
    file_path = os.path.join(store_dir, file.filename or f"document.{file_ext}")

    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    # Save accompanying image files (e.g. product photos for JSON datasets)
    if images:
        images_dir = os.path.join(store_dir, "images")
        os.makedirs(images_dir, exist_ok=True)
        for img_file in images:
            if img_file.filename:
                img_content = await img_file.read()
                img_path = os.path.join(images_dir, img_file.filename)
                with open(img_path, "wb") as f:
                    f.write(img_content)

    # Create document record
    document = KnowledgeDocument(
        id=doc_id,
        title=title,
        description=description,
        file_name=file.filename or f"document.{file_ext}",
        file_path=file_path,
        file_type=file_ext,
        file_size_bytes=len(content),
        mime_type=file.content_type,
        brain=brain_enum,
        sensitivity=sensitivity_enum,
        status=DocumentStatus.UPLOADING,
        uploaded_by_id=current_user.id,
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)

    # Run ingestion in background so upload returns immediately
    async def _ingest_in_background(doc_id: uuid.UUID):
        import structlog
        log = structlog.get_logger("knowledge.background")
        log.info("background_ingestion_started", document_id=str(doc_id))
        from app.db.session import AsyncSessionLocal
        from app.services.rag.knowledge_service import knowledge_service
        async with AsyncSessionLocal() as bg_db:
            doc = await bg_db.get(KnowledgeDocument, doc_id)
            if not doc:
                log.error("background_ingestion_doc_not_found", document_id=str(doc_id))
                return
            try:
                await knowledge_service.ingest_document(doc, bg_db)
                log.info("background_ingestion_completed", document_id=str(doc_id))
            except Exception as e:
                log.error("background_ingestion_failed", document_id=str(doc_id), error=str(e))

    background_tasks.add_task(_ingest_in_background, document.id)

    return DocumentUploadResponse(
        id=document.id,
        title=document.title,
        file_name=document.file_name,
        brain=document.brain,
        status=document.status,
        message="Document uploaded. Processing started in background.",
    )


@router.get("/documents", response_model=DocumentListResponse)
async def list_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    brain: Optional[str] = None,
    status: Optional[str] = None,
    file_type: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List documents with filters."""
    query = select(KnowledgeDocument)

    if brain:
        query = query.where(KnowledgeDocument.brain == brain)
    if status:
        query = query.where(KnowledgeDocument.status == status)
    if file_type:
        query = query.where(KnowledgeDocument.file_type == file_type)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    query = query.offset(skip).limit(limit).order_by(KnowledgeDocument.created_at.desc())
    result = await db.execute(query)
    documents = result.scalars().all()

    return DocumentListResponse(
        items=[DocumentResponse.model_validate(d) for d in documents],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/documents/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get document details."""
    result = await db.execute(
        select(KnowledgeDocument).where(KnowledgeDocument.id == document_id)
    )
    document = result.scalar_one_or_none()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    return DocumentResponse.model_validate(document)


@router.get("/documents/{document_id}/chunks", response_model=ChunkListResponse)
async def get_document_chunks(
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get all chunks for a document, ordered by chunk_index."""
    # Verify document exists
    doc_result = await db.execute(
        select(KnowledgeDocument).where(KnowledgeDocument.id == document_id)
    )
    if not doc_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Document not found")

    result = await db.execute(
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
    )
    chunks = result.scalars().all()

    return ChunkListResponse(
        items=[ChunkResponse.model_validate(c) for c in chunks],
        total=len(chunks),
    )


@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a document and its chunks."""
    from app.services.rag.knowledge_service import knowledge_service
    await knowledge_service.delete_document(document_id, db)
    return {"message": "Document deleted successfully"}


@router.post("/documents/{document_id}/reprocess")
async def reprocess_document(
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Re-ingest a document."""
    from app.services.rag.knowledge_service import knowledge_service
    document = await knowledge_service.reprocess_document(document_id, db)
    return DocumentResponse.model_validate(document)


@router.get("/brains", response_model=BrainListResponse)
async def list_brains(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List all brains with stats."""
    brains = []
    for brain_name in settings.ENABLED_BRAINS:
        # Document count
        doc_count = (await db.execute(
            select(func.count()).where(
                KnowledgeDocument.brain == brain_name,
                KnowledgeDocument.status == DocumentStatus.READY,
            )
        )).scalar() or 0

        # Chunk count
        chunk_count = (await db.execute(
            select(func.count()).select_from(DocumentChunk).join(KnowledgeDocument).where(
                KnowledgeDocument.brain == brain_name,
                KnowledgeDocument.status == DocumentStatus.READY,
            )
        )).scalar() or 0

        # Query count
        query_count = (await db.execute(
            select(func.count()).where(QueryLog.query_brain == brain_name)
        )).scalar() or 0

        # Avg confidence
        avg_conf = (await db.execute(
            select(func.avg(QueryLog.response_confidence)).where(
                QueryLog.query_brain == brain_name
            )
        )).scalar()

        brains.append(BrainStatsResponse(
            brain=brain_name,
            document_count=doc_count,
            chunk_count=chunk_count,
            query_count=query_count,
            avg_confidence=float(avg_conf) if avg_conf else None,
        ))

    return BrainListResponse(brains=brains)


@router.get("/diagnostics")
async def retrieval_diagnostics(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Retrieval pipeline health diagnostics."""
    from app.services.rag.bm25_search import bm25_search
    from app.services.rag.vector_store import vector_store

    # DB chunk count
    db_chunk_count = (await db.execute(
        select(func.count()).select_from(DocumentChunk)
        .join(KnowledgeDocument)
        .where(KnowledgeDocument.status == DocumentStatus.READY)
    )).scalar() or 0

    # Vector store count
    try:
        vs_stats = vector_store.get_collection_stats()
    except Exception as e:
        vs_stats = {"error": str(e)}

    return {
        "bm25_ready": bm25_search.is_ready,
        "bm25_chunks": len(bm25_search._chunk_ids),
        "vector_store": vs_stats,
        "db_ready_chunks": db_chunk_count,
        "config": {
            "vector_weight": settings.VECTOR_WEIGHT,
            "bm25_weight": settings.BM25_WEIGHT,
            "top_k": settings.RAG_RERANK_TOP_K,
        },
    }


@router.get("/brains/{brain}/stats", response_model=BrainStatsResponse)
async def get_brain_stats(
    brain: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get stats for a specific brain."""
    doc_count = (await db.execute(
        select(func.count()).where(
            KnowledgeDocument.brain == brain,
            KnowledgeDocument.status == DocumentStatus.READY,
        )
    )).scalar() or 0

    chunk_count = (await db.execute(
        select(func.count()).select_from(DocumentChunk).join(KnowledgeDocument).where(
            KnowledgeDocument.brain == brain,
        )
    )).scalar() or 0

    query_count = (await db.execute(
        select(func.count()).where(QueryLog.query_brain == brain)
    )).scalar() or 0

    avg_conf = (await db.execute(
        select(func.avg(QueryLog.response_confidence)).where(
            QueryLog.query_brain == brain
        )
    )).scalar()

    return BrainStatsResponse(
        brain=brain,
        document_count=doc_count,
        chunk_count=chunk_count,
        query_count=query_count,
        avg_confidence=float(avg_conf) if avg_conf else None,
    )
