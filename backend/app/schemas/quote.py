"""
Magari AiGENT Quote Schemas
"""
from typing import Optional, List
from datetime import datetime, date
from uuid import UUID
from pydantic import BaseModel, Field

from app.models.quote import QuoteStatus


class LineItemCreate(BaseModel):
    product_name: str = Field(..., min_length=1, max_length=255)
    product_reference: Optional[str] = None
    description: Optional[str] = None
    dimensions: Optional[str] = None
    material: Optional[str] = None
    quantity: int = Field(1, ge=1)
    unit_price: float = Field(0.0, ge=0)
    sort_order: int = 0


class LineItemUpdate(BaseModel):
    product_name: Optional[str] = None
    product_reference: Optional[str] = None
    description: Optional[str] = None
    dimensions: Optional[str] = None
    material: Optional[str] = None
    quantity: Optional[int] = Field(None, ge=1)
    unit_price: Optional[float] = Field(None, ge=0)
    sort_order: Optional[int] = None


class LineItemResponse(BaseModel):
    id: UUID
    quote_id: UUID
    product_name: str
    product_reference: Optional[str] = None
    description: Optional[str] = None
    dimensions: Optional[str] = None
    material: Optional[str] = None
    quantity: int
    unit_price: float
    total_price: float
    sort_order: int

    class Config:
        from_attributes = True


class QuoteCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    customer_name: str = Field(..., min_length=1, max_length=255)
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    customer_address: Optional[str] = None
    discount_percent: float = 0.0
    tax_percent: float = 18.0
    notes: Optional[str] = None
    valid_until: Optional[date] = None
    line_items: List[LineItemCreate] = []


class QuoteUpdate(BaseModel):
    title: Optional[str] = None
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    customer_address: Optional[str] = None
    status: Optional[QuoteStatus] = None
    discount_percent: Optional[float] = None
    tax_percent: Optional[float] = None
    notes: Optional[str] = None
    valid_until: Optional[date] = None


class QuoteResponse(BaseModel):
    id: UUID
    quote_number: str
    title: str
    customer_name: str
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    customer_address: Optional[str] = None
    status: QuoteStatus
    subtotal: float
    discount_percent: float
    tax_percent: float
    total_amount: float
    notes: Optional[str] = None
    valid_until: Optional[date] = None
    created_by_id: Optional[UUID] = None
    created_by_name: Optional[str] = None
    item_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class QuoteDetailResponse(QuoteResponse):
    line_items: List[LineItemResponse] = []


class QuoteListResponse(BaseModel):
    items: List[QuoteResponse]
    total: int
    skip: int
    limit: int


class AIBuildRequest(BaseModel):
    description: str = Field(..., min_length=10)
    customer_name: Optional[str] = None
    budget_hint: Optional[str] = None
