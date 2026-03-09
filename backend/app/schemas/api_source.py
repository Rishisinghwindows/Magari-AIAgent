"""
Pydantic schemas for API Source CRUD operations.
"""

import re
import uuid
from datetime import datetime
from typing import Optional, Dict, Any

from pydantic import BaseModel, Field, field_validator


def _slugify(name: str) -> str:
    """Convert a name to a URL-safe slug."""
    slug = name.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    slug = re.sub(r"-+", "-", slug).strip("-")
    return slug


class ApiSourceCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    base_url: str = Field(..., min_length=1, max_length=2048)
    method: str = Field(default="GET")
    headers: Optional[Dict[str, str]] = None
    query_template: Optional[str] = None
    timeout_seconds: int = Field(default=10, ge=1, le=120)

    @field_validator("method")
    @classmethod
    def validate_method(cls, v: str) -> str:
        v = v.upper()
        if v not in ("GET", "POST"):
            raise ValueError("method must be GET or POST")
        return v


class ApiSourceUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    base_url: Optional[str] = Field(None, min_length=1, max_length=2048)
    method: Optional[str] = None
    headers: Optional[Dict[str, str]] = None
    query_template: Optional[str] = None
    timeout_seconds: Optional[int] = Field(None, ge=1, le=120)
    is_active: Optional[bool] = None

    @field_validator("method")
    @classmethod
    def validate_method(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = v.upper()
        if v not in ("GET", "POST"):
            raise ValueError("method must be GET or POST")
        return v


class ApiSourceResponse(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    description: Optional[str] = None
    base_url: str
    method: str
    headers: Optional[Dict[str, str]] = None
    query_template: Optional[str] = None
    timeout_seconds: int
    is_active: bool
    created_by_id: Optional[uuid.UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ApiSourceTestRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Sample query to test the API with")


class ApiSourceTestResponse(BaseModel):
    success: bool
    status_code: Optional[int] = None
    response_data: Optional[Any] = None
    error: Optional[str] = None
    elapsed_ms: Optional[int] = None
