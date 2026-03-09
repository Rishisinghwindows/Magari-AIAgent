"""
Magari AiGENT Knowledge Schemas

Schemas for document upload, knowledge base operations, and brain stats.
"""
from typing import Optional, List
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field

from app.models.knowledge_document import KnowledgeBrain, DocumentSensitivity, DocumentStatus


class DocumentUploadResponse(BaseModel):
    """Response after uploading a document"""
    id: UUID
    title: str
    file_name: str
    brain: KnowledgeBrain
    status: DocumentStatus
    message: str = "Document uploaded successfully"

    class Config:
        from_attributes = True


class DocumentResponse(BaseModel):
    """Full document response"""
    id: UUID
    title: str
    description: Optional[str] = None
    file_name: str
    file_type: str
    file_size_bytes: int
    brain: KnowledgeBrain
    sensitivity: DocumentSensitivity
    status: DocumentStatus
    processing_error: Optional[str] = None
    chunk_count: int = 0
    total_tokens: int = 0
    page_count: Optional[int] = None
    tags: Optional[dict] = None
    uploaded_by_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime
    processed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """Paginated document list"""
    items: List[DocumentResponse]
    total: int
    skip: int
    limit: int


class ChunkResponse(BaseModel):
    """Document chunk response"""
    id: UUID
    content: str
    token_count: int
    chunk_index: int
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    is_table: bool = False
    image_paths: Optional[List[str]] = None

    class Config:
        from_attributes = True


class ChunkListResponse(BaseModel):
    """List of chunks for a document"""
    items: List[ChunkResponse]
    total: int


class BrainStatsResponse(BaseModel):
    """Statistics for a knowledge brain"""
    brain: str
    document_count: int = 0
    chunk_count: int = 0
    total_tokens: int = 0
    query_count: int = 0
    avg_confidence: Optional[float] = None


class BrainListResponse(BaseModel):
    """List of all brains with stats"""
    brains: List[BrainStatsResponse]
