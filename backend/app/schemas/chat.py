"""
Magari AiGENT Chat Schemas

Schemas for chat requests and responses with citations.
"""
from typing import Optional, List
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field


class Citation(BaseModel):
    """A citation from the knowledge base"""
    document_id: UUID
    document_title: str
    chunk_id: UUID
    content_snippet: str
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    relevance_score: float = 0.0
    image_urls: Optional[List[str]] = None


class ChatRequest(BaseModel):
    """Chat message request"""
    message: str = Field(..., min_length=1, max_length=5000)
    conversation_id: Optional[UUID] = None
    brain: Optional[str] = None
    include_citations: bool = True


class ChatResponse(BaseModel):
    """Chat message response with citations"""
    content: str
    conversation_id: UUID
    message_id: UUID
    citations: List[Citation] = []
    brain_used: Optional[str] = None
    confidence: Optional[float] = None
    processing_time_ms: Optional[int] = None
    model_used: str = "llama3.1:8b"


class ConversationResponse(BaseModel):
    """Conversation with messages"""
    id: UUID
    status: str
    current_context: str
    turn_count: int
    created_at: datetime
    messages: List[dict] = []

    class Config:
        from_attributes = True
