"""
Magari AiGENT API Source Model

Registered external REST APIs that the agent can call to fetch live data.
"""

import enum
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import String, Boolean, DateTime, Enum, Integer, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.session import Base


class HttpMethod(str, enum.Enum):
    GET = "GET"
    POST = "POST"


class ApiSource(Base):
    """Registered external API source that the agent can query."""
    __tablename__ = "api_sources"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    # Identity
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # API Config
    base_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    method: Mapped[HttpMethod] = mapped_column(
        Enum(HttpMethod, values_callable=lambda x: [e.value for e in x], create_constraint=False, native_enum=False),
        default=HttpMethod.GET,
        nullable=False,
    )
    headers: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    query_template: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="URL path template with {query} placeholder, or POST body template",
    )

    # Settings
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Tracking
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    created_by = relationship("User", foreign_keys=[created_by_id])

    def __repr__(self) -> str:
        return f"<ApiSource {self.name} ({self.slug})>"
