"""
Magari AiGENT User Schemas
"""
from typing import Optional, List
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field, EmailStr
from app.models.user import UserRole, UserStatus


class UserUpdate(BaseModel):
    """User update schema"""
    full_name: Optional[str] = Field(None, min_length=1, max_length=200)
    email: Optional[EmailStr] = None
    phone_number: Optional[str] = None
    department: Optional[str] = None
    job_title: Optional[str] = None
    access_brains: Optional[List[str]] = None


class UserResponse(BaseModel):
    """User response schema"""
    id: UUID
    email: str
    phone_number: Optional[str] = None
    full_name: str
    role: UserRole
    status: UserStatus
    department: Optional[str] = None
    job_title: Optional[str] = None
    access_brains: Optional[List[str]] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class UserListResponse(BaseModel):
    """User list response"""
    items: List[UserResponse]
    total: int
    skip: int
    limit: int
