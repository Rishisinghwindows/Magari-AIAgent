"""
Magari AiGENT Query Log Model

Logs all queries for analytics and quality tracking.
"""

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import String, Integer, Float, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.session import Base


class QueryLog(Base):
    """Log of all knowledge queries for analytics."""
    __tablename__ = "query_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # Query details
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    query_brain: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        index=True,
        comment="Brain that was queried"
    )

    # Retrieval info
    chunks_retrieved: Mapped[int] = mapped_column(Integer, default=0)
    response_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    response_time_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Response
    response_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    citations: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Citations used in response"
    )

    # User feedback
    user_rating: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="1-5 star rating from user"
    )
    user_feedback: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # User who made the query
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Conversation reference
    conversation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True
    )

    # Relationships
    user: Mapped[Optional["User"]] = relationship("User")

    def __repr__(self) -> str:
        return f"<QueryLog {self.query_brain} ({self.response_confidence})>"
