"""
Magari AiGENT Lead Model

Lead generation and pipeline tracking.
"""

import enum
import uuid
from datetime import datetime
from typing import Optional, List

from sqlalchemy import (
    String, Integer, Float, DateTime, Enum, Text, ForeignKey, Index
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.session import Base


class LeadSource(str, enum.Enum):
    CHAT = "chat"
    MANUAL = "manual"
    WEBSITE = "website"
    REFERRAL = "referral"
    EVENT = "event"


class LeadStatus(str, enum.Enum):
    NEW = "new"
    QUALIFIED = "qualified"
    CONTACTED = "contacted"
    PROPOSAL_SENT = "proposal_sent"
    NEGOTIATION = "negotiation"
    CONVERTED = "converted"
    LOST = "lost"


class InteractionType(str, enum.Enum):
    CHAT_MESSAGE = "chat_message"
    EMAIL = "email"
    CALL = "call"
    MEETING = "meeting"
    NOTE = "note"
    STATUS_CHANGE = "status_change"
    AI_SCORED = "ai_scored"


class Lead(Base):
    """Sales lead."""
    __tablename__ = "leads"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # Lead identifier
    lead_number: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        index=True,
        nullable=False
    )

    # Contact info
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    company: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Pipeline
    source: Mapped[LeadSource] = mapped_column(
        Enum(LeadSource, values_callable=lambda x: [e.value for e in x], create_constraint=False, native_enum=False),
        default=LeadSource.MANUAL,
        nullable=False,
        index=True
    )
    status: Mapped[LeadStatus] = mapped_column(
        Enum(LeadStatus, values_callable=lambda x: [e.value for e in x], create_constraint=False, native_enum=False),
        default=LeadStatus.NEW,
        nullable=False,
        index=True
    )

    # Scoring
    score: Mapped[int] = mapped_column(Integer, default=0)
    score_breakdown: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Interest
    budget_range: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    product_interests: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Assignment
    assigned_to_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Conversation link
    conversation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True
    )

    # Notes
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    lost_reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Conversion
    converted_quote_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("quotes.id", ondelete="SET NULL"),
        nullable=True
    )

    last_contacted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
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

    # Relationships
    assigned_to: Mapped[Optional["User"]] = relationship("User", foreign_keys=[assigned_to_id])
    interactions: Mapped[List["LeadInteraction"]] = relationship(
        "LeadInteraction", back_populates="lead", cascade="all, delete-orphan",
        order_by="LeadInteraction.created_at.desc()"
    )

    __table_args__ = (
        Index("ix_leads_status_score", "status", "score"),
    )

    def __repr__(self) -> str:
        return f"<Lead {self.lead_number} ({self.status.value}, score={self.score})>"


class LeadInteraction(Base):
    """Interaction log for a lead."""
    __tablename__ = "lead_interactions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    lead_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("leads.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    interaction_type: Mapped[InteractionType] = mapped_column(
        Enum(InteractionType, values_callable=lambda x: [e.value for e in x], create_constraint=False, native_enum=False),
        nullable=False
    )

    content: Mapped[str] = mapped_column(Text, nullable=False)

    performed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )

    extra_data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # Relationships
    lead: Mapped["Lead"] = relationship("Lead", back_populates="interactions")
    performed_by: Mapped[Optional["User"]] = relationship("User")

    def __repr__(self) -> str:
        return f"<LeadInteraction {self.interaction_type.value}>"
