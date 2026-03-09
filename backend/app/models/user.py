"""
Magari AiGENT User Model

User accounts for sales, design, operations, leadership, and admin users.
"""

import enum
import uuid
from datetime import datetime
from typing import Optional, List

from sqlalchemy import (
    String, Boolean, DateTime, Enum, Index, Text, VARCHAR
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.session import Base


class UserRole(str, enum.Enum):
    """User role types in Magari AiGENT"""
    SALES = "sales"
    DESIGN = "design"
    OPERATIONS = "operations"
    LEADERSHIP = "leadership"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"


class UserStatus(str, enum.Enum):
    """User account status"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    PENDING_VERIFICATION = "pending_verification"


class User(Base):
    """
    User model for all Magari platform users.
    """
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # Primary identifiers
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )
    phone_number: Mapped[Optional[str]] = mapped_column(
        String(20),
        unique=True,
        index=True,
        nullable=True
    )

    # Profile
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    profile_photo_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Role & Status
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, values_callable=lambda x: [e.value for e in x], create_constraint=False, native_enum=False),
        default=UserRole.SALES,
        nullable=False,
        index=True
    )
    status: Mapped[UserStatus] = mapped_column(
        Enum(UserStatus, values_callable=lambda x: [e.value for e in x], create_constraint=False, native_enum=False),
        default=UserStatus.ACTIVE,
        nullable=False,
        index=True
    )

    # Work info
    department: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    job_title: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Brain access control
    access_brains: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="List of brain names the user can access"
    )

    # Authentication
    password_hash: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="Hashed password for login"
    )
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)

    # Preferences
    preferred_language: Mapped[str] = mapped_column(
        String(10),
        default="en"
    )

    # Metadata
    extra_data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Timestamps
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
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
    conversations: Mapped[List["Conversation"]] = relationship("Conversation", back_populates="user")

    __table_args__ = (
        Index("ix_users_status_role", "status", "role"),
    )

    def __repr__(self) -> str:
        return f"<User {self.email} ({self.role.value})>"

    @property
    def display_name(self) -> str:
        return self.full_name or self.email

    @property
    def is_leadership_or_above(self) -> bool:
        return self.role in [
            UserRole.LEADERSHIP,
            UserRole.ADMIN,
            UserRole.SUPER_ADMIN,
        ]

    @property
    def is_admin(self) -> bool:
        return self.role in [UserRole.ADMIN, UserRole.SUPER_ADMIN]

    def has_brain_access(self, brain: str) -> bool:
        if self.is_admin:
            return True
        if not self.access_brains:
            return True  # No restrictions = access all
        return brain in self.access_brains
