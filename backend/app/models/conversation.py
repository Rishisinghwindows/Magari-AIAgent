"""
Magari AiGENT Conversation and Message Models

Chat/conversation tracking for web and mobile.
"""

import enum
import uuid
from datetime import datetime
from typing import Optional, List, TYPE_CHECKING

from sqlalchemy import String, DateTime, Enum, ForeignKey, Text, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.session import Base

if TYPE_CHECKING:
    from .user import User


class ConversationStatus(str, enum.Enum):
    """Conversation status"""
    ACTIVE = "active"
    WAITING_INPUT = "waiting_input"
    COMPLETED = "completed"
    EXPIRED = "expired"


class ConversationContext(str, enum.Enum):
    """Current context/flow in the conversation"""
    KNOWLEDGE_QUERY = "knowledge_query"
    PRODUCT_INQUIRY = "product_inquiry"
    ORDER_STATUS = "order_status"
    DESIGN_CONSULTATION = "design_consultation"
    SOP_LOOKUP = "sop_lookup"
    TRAINING_QUERY = "training_query"
    GENERAL = "general"


class MessageType(str, enum.Enum):
    """Types of messages"""
    TEXT = "text"
    DOCUMENT = "document"
    SYSTEM = "system"


class MessageDirection(str, enum.Enum):
    """Message direction"""
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class MessageStatus(str, enum.Enum):
    """Message delivery status"""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"


class Conversation(Base):
    """Conversation model for chat sessions."""
    __tablename__ = "conversations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # User (nullable for guest/anonymous chat)
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    # Platform
    platform: Mapped[str] = mapped_column(
        String(50),
        default="web",
        comment="Platform: web, mobile"
    )

    # Status and context
    status: Mapped[ConversationStatus] = mapped_column(
        Enum(ConversationStatus, values_callable=lambda x: [e.value for e in x], create_constraint=False, native_enum=False),
        default=ConversationStatus.ACTIVE,
        nullable=False
    )
    current_context: Mapped[ConversationContext] = mapped_column(
        Enum(ConversationContext, values_callable=lambda x: [e.value for e in x], create_constraint=False, native_enum=False),
        default=ConversationContext.GENERAL,
        nullable=False
    )

    # State data
    context_data: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="State data for current context"
    )

    # AI context
    ai_context_summary: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="AI-generated summary of conversation for context"
    )

    # Turn count
    turn_count: Mapped[int] = mapped_column(default=0)

    # Language
    detected_language: Mapped[str] = mapped_column(
        String(10),
        default="en"
    )

    # Timestamps
    last_message_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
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

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="conversations")
    messages: Mapped[List["Message"]] = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at"
    )

    __table_args__ = (
        Index("ix_conversations_user_status", "user_id", "status"),
        Index("ix_conversations_last_message", "last_message_at"),
    )

    def __repr__(self) -> str:
        return f"<Conversation {self.id} ({self.platform})>"


class Message(Base):
    """Message model for individual messages in a conversation."""
    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # Conversation
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Direction and type
    direction: Mapped[MessageDirection] = mapped_column(
        Enum(MessageDirection, values_callable=lambda x: [e.value for e in x], create_constraint=False, native_enum=False),
        nullable=False
    )
    message_type: Mapped[MessageType] = mapped_column(
        Enum(MessageType, values_callable=lambda x: [e.value for e in x], create_constraint=False, native_enum=False),
        default=MessageType.TEXT,
        nullable=False
    )

    # Content
    content: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Text content"
    )

    # AI processing
    intent_detected: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )
    entities_extracted: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True
    )

    # Citations for RAG responses
    citations: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Citations from knowledge base"
    )
    brain_used: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )
    confidence: Mapped[Optional[float]] = mapped_column(nullable=True)

    # Metadata
    extra_data: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True
    )

    # Status
    status: Mapped[MessageStatus] = mapped_column(
        Enum(MessageStatus, values_callable=lambda x: [e.value for e in x], create_constraint=False, native_enum=False),
        default=MessageStatus.SENT,
        nullable=False
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True
    )

    # Relationships
    conversation: Mapped["Conversation"] = relationship("Conversation", back_populates="messages")

    def __repr__(self) -> str:
        return f"<Message {self.direction.value} ({self.message_type.value})>"
