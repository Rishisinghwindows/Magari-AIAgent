"""
Magari AiGENT Lead Schemas
"""
from typing import Optional, List, Dict
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field

from app.models.lead import LeadSource, LeadStatus, InteractionType


class LeadCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    email: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    source: LeadSource = LeadSource.MANUAL
    budget_range: Optional[str] = None
    product_interests: Optional[List[str]] = None
    notes: Optional[str] = None


class LeadUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    source: Optional[LeadSource] = None
    status: Optional[LeadStatus] = None
    budget_range: Optional[str] = None
    product_interests: Optional[List[str]] = None
    notes: Optional[str] = None
    lost_reason: Optional[str] = None


class LeadInteractionCreate(BaseModel):
    interaction_type: InteractionType
    content: str = Field(..., min_length=1)
    extra_data: Optional[dict] = None


class LeadInteractionResponse(BaseModel):
    id: UUID
    lead_id: UUID
    interaction_type: InteractionType
    content: str
    performed_by_id: Optional[UUID] = None
    performed_by_name: Optional[str] = None
    extra_data: Optional[dict] = None
    created_at: datetime

    class Config:
        from_attributes = True


class LeadResponse(BaseModel):
    id: UUID
    lead_number: str
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    source: LeadSource
    status: LeadStatus
    score: int
    score_breakdown: Optional[dict] = None
    budget_range: Optional[str] = None
    product_interests: Optional[list] = None
    assigned_to_id: Optional[UUID] = None
    assigned_to_name: Optional[str] = None
    conversation_id: Optional[UUID] = None
    notes: Optional[str] = None
    lost_reason: Optional[str] = None
    converted_quote_id: Optional[UUID] = None
    last_contacted_at: Optional[datetime] = None
    interaction_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class LeadDetailResponse(LeadResponse):
    interactions: List[LeadInteractionResponse] = []


class LeadListResponse(BaseModel):
    items: List[LeadResponse]
    total: int
    skip: int
    limit: int


class LeadPipelineResponse(BaseModel):
    """Leads grouped by status for kanban view."""
    pipeline: Dict[str, List[LeadResponse]]
    total: int


class LeadStatsResponse(BaseModel):
    total_leads: int
    new_leads: int
    qualified_leads: int
    converted_leads: int
    lost_leads: int
    conversion_rate: float
    avg_score: float
    by_source: dict
