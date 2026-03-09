"""
Pydantic schemas for Magari AiGENT API
"""
from .auth import (
    LoginRequest,
    TokenResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
)
from .user import (
    UserUpdate,
    UserResponse,
    UserListResponse,
)
from .knowledge import (
    DocumentUploadResponse,
    DocumentResponse,
    DocumentListResponse,
    ChunkResponse,
    BrainStatsResponse,
    BrainListResponse,
)
from .chat import (
    Citation,
    ChatRequest,
    ChatResponse,
    ConversationResponse,
)
from .api_source import (
    ApiSourceCreate,
    ApiSourceUpdate,
    ApiSourceResponse,
    ApiSourceTestRequest,
    ApiSourceTestResponse,
)

__all__ = [
    # Auth
    "LoginRequest",
    "TokenResponse",
    "RefreshTokenRequest",
    "RefreshTokenResponse",
    # User
    "UserUpdate",
    "UserResponse",
    "UserListResponse",
    # Knowledge
    "DocumentUploadResponse",
    "DocumentResponse",
    "DocumentListResponse",
    "ChunkResponse",
    "BrainStatsResponse",
    "BrainListResponse",
    # Chat
    "Citation",
    "ChatRequest",
    "ChatResponse",
    "ConversationResponse",
    # API Sources
    "ApiSourceCreate",
    "ApiSourceUpdate",
    "ApiSourceResponse",
    "ApiSourceTestRequest",
    "ApiSourceTestResponse",
]
