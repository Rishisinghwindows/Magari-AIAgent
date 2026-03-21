"""
Magari AiGENT Quote & BOQ Model

Quotes with line items for furniture sales.
"""

import enum
import uuid
from datetime import datetime, date
from typing import Optional, List

from sqlalchemy import (
    String, DateTime, Date, Enum, Integer, Float, Text, ForeignKey, Index
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.session import Base


class QuoteStatus(str, enum.Enum):
    DRAFT = "draft"
    SENT = "sent"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"


class Quote(Base):
    """Sales quote / Bill of Quantities."""
    __tablename__ = "quotes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # Quote identifier
    quote_number: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        index=True,
        nullable=False
    )

    title: Mapped[str] = mapped_column(String(500), nullable=False)

    # Customer info
    customer_name: Mapped[str] = mapped_column(String(255), nullable=False)
    customer_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    customer_phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    customer_address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Status
    status: Mapped[QuoteStatus] = mapped_column(
        Enum(QuoteStatus, values_callable=lambda x: [e.value for e in x], create_constraint=False, native_enum=False),
        default=QuoteStatus.DRAFT,
        nullable=False,
        index=True
    )

    # Financials
    subtotal: Mapped[float] = mapped_column(Float, default=0.0)
    discount_percent: Mapped[float] = mapped_column(Float, default=0.0)
    tax_percent: Mapped[float] = mapped_column(Float, default=18.0)  # GST default
    total_amount: Mapped[float] = mapped_column(Float, default=0.0)

    # Notes & Validity
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    valid_until: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    # Creator
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Optional conversation link
    conversation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="SET NULL"),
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

    # Relationships
    created_by: Mapped[Optional["User"]] = relationship("User", foreign_keys=[created_by_id])
    line_items: Mapped[List["QuoteLineItem"]] = relationship(
        "QuoteLineItem", back_populates="quote", cascade="all, delete-orphan",
        order_by="QuoteLineItem.sort_order"
    )

    __table_args__ = (
        Index("ix_quotes_status_created", "status", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Quote {self.quote_number} ({self.status.value})>"

    def recalculate_totals(self):
        """Recalculate subtotal and total from line items."""
        self.subtotal = sum(item.total_price for item in self.line_items)
        discount = self.subtotal * (self.discount_percent / 100)
        taxable = self.subtotal - discount
        tax = taxable * (self.tax_percent / 100)
        self.total_amount = round(taxable + tax, 2)


class QuoteLineItem(Base):
    """Line item in a quote."""
    __tablename__ = "quote_line_items"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    quote_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("quotes.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    product_name: Mapped[str] = mapped_column(String(255), nullable=False)
    product_reference: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    dimensions: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    material: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    quantity: Mapped[int] = mapped_column(Integer, default=1)
    unit_price: Mapped[float] = mapped_column(Float, default=0.0)
    total_price: Mapped[float] = mapped_column(Float, default=0.0)

    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    # Relationships
    quote: Mapped["Quote"] = relationship("Quote", back_populates="line_items")

    def __repr__(self) -> str:
        return f"<QuoteLineItem {self.product_name} x{self.quantity}>"
