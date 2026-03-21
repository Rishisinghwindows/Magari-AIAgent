"""
Magari AiGENT Saved Query Model

Saved NL-to-SQL analytics queries.
"""

import enum
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import String, Boolean, DateTime, Enum, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.session import Base


class QueryType(str, enum.Enum):
    SUMMARY = "summary"
    TABLE = "table"
    CHART = "chart"
    COUNT = "count"


class SavedQuery(Base):
    """Saved analytics query."""
    __tablename__ = "saved_queries"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    natural_language_query: Mapped[str] = mapped_column(Text, nullable=False)
    generated_sql: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="For audit only — never executed raw")

    query_type: Mapped[QueryType] = mapped_column(
        Enum(QueryType, values_callable=lambda x: [e.value for e in x], create_constraint=False, native_enum=False),
        default=QueryType.SUMMARY,
        nullable=False
    )

    target_tables: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    result_cache: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    cached_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False)

    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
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
    created_by: Mapped[Optional["User"]] = relationship("User")

    def __repr__(self) -> str:
        return f"<SavedQuery {self.title}>"
