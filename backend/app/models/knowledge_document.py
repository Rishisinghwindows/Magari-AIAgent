"""
Magari AiGENT Knowledge Document Model

Stores metadata about uploaded documents in the knowledge base.
"""

import enum
import uuid
from datetime import datetime
from typing import Optional, List

from sqlalchemy import String, Integer, DateTime, Enum, ForeignKey, Text, BigInteger
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.session import Base


class KnowledgeBrain(str, enum.Enum):
    """Knowledge brain categories"""
    PRODUCT = "product"
    MATERIALS = "materials"
    ERGONOMICS = "ergonomics"
    DESIGN = "design"
    SOPS = "sops"
    TRAINING = "training"


class DocumentSensitivity(str, enum.Enum):
    """Document sensitivity levels"""
    PUBLIC = "public"
    INTERNAL = "internal"
    RESTRICTED = "restricted"
    CONFIDENTIAL = "confidential"


class DocumentStatus(str, enum.Enum):
    """Document processing status"""
    UPLOADING = "uploading"
    PROCESSING = "processing"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"
    READY = "ready"
    ERROR = "error"
    ARCHIVED = "archived"


class KnowledgeDocument(Base):
    """Knowledge document stored in the RAG pipeline."""
    __tablename__ = "knowledge_documents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # Document metadata
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    file_name: Mapped[str] = mapped_column(String(500), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_type: Mapped[str] = mapped_column(String(50), nullable=False, comment="pdf, docx, xlsx, csv")
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    mime_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Classification
    brain: Mapped[KnowledgeBrain] = mapped_column(
        Enum(KnowledgeBrain, values_callable=lambda x: [e.value for e in x], create_constraint=False, native_enum=False),
        nullable=False,
        index=True
    )
    sensitivity: Mapped[DocumentSensitivity] = mapped_column(
        Enum(DocumentSensitivity, values_callable=lambda x: [e.value for e in x], create_constraint=False, native_enum=False),
        default=DocumentSensitivity.INTERNAL,
        nullable=False
    )

    # Processing status
    status: Mapped[DocumentStatus] = mapped_column(
        Enum(DocumentStatus, values_callable=lambda x: [e.value for e in x], create_constraint=False, native_enum=False),
        default=DocumentStatus.UPLOADING,
        nullable=False,
        index=True
    )
    processing_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Chunk info
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0)
    page_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Tags and metadata
    tags: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    extra_metadata: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Upload info
    uploaded_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
    processed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Relationships
    uploaded_by: Mapped[Optional["User"]] = relationship("User")
    chunks: Mapped[List["DocumentChunk"]] = relationship(
        "DocumentChunk",
        back_populates="document",
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<KnowledgeDocument {self.title} ({self.brain.value})>"
