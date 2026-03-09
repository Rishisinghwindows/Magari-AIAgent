"""
Magari AiGENT Document Chunk Model

Individual chunks of documents for RAG retrieval.
"""

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import String, Integer, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.session import Base


class DocumentChunk(Base):
    """Individual chunk of a knowledge document."""
    __tablename__ = "document_chunks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # Parent document
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("knowledge_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Content
    content: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, default=0)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False, comment="Order within document")

    # Location in source document
    page_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    section_title: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Table handling
    is_table: Mapped[bool] = mapped_column(Boolean, default=False)
    table_data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Image references
    image_paths: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="List of relative image file paths for this chunk's page"
    )

    # Search metadata
    keywords: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Extracted keywords for BM25"
    )

    # Vector store reference
    embedding_id: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="ID in ChromaDB vector store"
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # Relationships
    document: Mapped["KnowledgeDocument"] = relationship(
        "KnowledgeDocument",
        back_populates="chunks"
    )

    def __repr__(self) -> str:
        return f"<DocumentChunk {self.chunk_index} of {self.document_id}>"
