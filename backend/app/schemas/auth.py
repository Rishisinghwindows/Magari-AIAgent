"""
Magari AiGENT Authentication Schemas
"""
from typing import Optional
from pydantic import BaseModel, Field, EmailStr
from .user import UserResponse


class LoginRequest(BaseModel):
    """Email + password login request"""
    email: EmailStr
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    """JWT token response"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class RefreshTokenRequest(BaseModel):
    """Token refresh request"""
    refresh_token: str


class RefreshTokenResponse(BaseModel):
    """Token refresh response"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
