"""
Magari AiGENT Analytics Agent Schemas
"""
from typing import Optional, List, Any
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field

from app.models.saved_query import QueryType


class NLQueryRequest(BaseModel):
    query: str = Field(..., min_length=3)


class NLQueryResponse(BaseModel):
    summary: str
    data_table: Optional[List[dict]] = None
    chart_config: Optional[dict] = None
    tables_queried: List[str] = []
    processing_time_ms: int = 0
    query_type: QueryType = QueryType.SUMMARY


class SavedQueryCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    natural_language_query: str
    query_type: QueryType = QueryType.SUMMARY
    is_pinned: bool = False


class SavedQueryResponse(BaseModel):
    id: UUID
    title: str
    description: Optional[str] = None
    natural_language_query: str
    query_type: QueryType
    target_tables: Optional[list] = None
    result_cache: Optional[dict] = None
    cached_at: Optional[datetime] = None
    is_pinned: bool
    created_by_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SavedQueryListResponse(BaseModel):
    items: List[SavedQueryResponse]
    total: int
