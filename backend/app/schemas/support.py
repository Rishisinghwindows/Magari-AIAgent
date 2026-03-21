"""
Magari AiGENT Support Ticket Schemas
"""
from typing import Optional, List
from datetime import datetime, date
from uuid import UUID
from pydantic import BaseModel, Field

from app.models.support_ticket import TicketCategory, TicketPriority, TicketStatus, InstallationStatus


class TicketCreate(BaseModel):
    customer_name: str = Field(..., min_length=1, max_length=255)
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    subject: str = Field(..., min_length=1, max_length=500)
    description: str = Field(..., min_length=1)
    category: TicketCategory = TicketCategory.GENERAL
    priority: TicketPriority = TicketPriority.MEDIUM
    product_name: Optional[str] = None
    purchase_date: Optional[date] = None
    warranty_expiry: Optional[date] = None
    installation_status: InstallationStatus = InstallationStatus.NA
    installation_date: Optional[date] = None


class TicketUpdate(BaseModel):
    subject: Optional[str] = None
    description: Optional[str] = None
    category: Optional[TicketCategory] = None
    priority: Optional[TicketPriority] = None
    status: Optional[TicketStatus] = None
    product_name: Optional[str] = None
    installation_status: Optional[InstallationStatus] = None
    installation_date: Optional[date] = None
    assigned_to_id: Optional[UUID] = None
    resolution_notes: Optional[str] = None


class TicketReplyCreate(BaseModel):
    content: str = Field(..., min_length=1)
    is_internal_note: bool = False


class TicketReplyResponse(BaseModel):
    id: UUID
    ticket_id: UUID
    user_id: Optional[UUID] = None
    content: str
    is_ai_generated: bool
    is_internal_note: bool
    attachments: Optional[dict] = None
    created_at: datetime
    user_name: Optional[str] = None

    class Config:
        from_attributes = True


class TicketResponse(BaseModel):
    id: UUID
    ticket_number: str
    customer_name: str
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    subject: str
    description: str
    category: TicketCategory
    priority: TicketPriority
    status: TicketStatus
    product_name: Optional[str] = None
    purchase_date: Optional[date] = None
    warranty_expiry: Optional[date] = None
    installation_status: InstallationStatus
    installation_date: Optional[date] = None
    assigned_to_id: Optional[UUID] = None
    assigned_to_name: Optional[str] = None
    escalation_reason: Optional[str] = None
    resolution_notes: Optional[str] = None
    resolved_at: Optional[datetime] = None
    reply_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TicketDetailResponse(TicketResponse):
    replies: List[TicketReplyResponse] = []


class TicketListResponse(BaseModel):
    items: List[TicketResponse]
    total: int
    skip: int
    limit: int


class TicketStatsResponse(BaseModel):
    open_count: int
    in_progress_count: int
    escalated_count: int
    resolved_today: int
    avg_resolution_hours: Optional[float] = None
    by_category: dict
