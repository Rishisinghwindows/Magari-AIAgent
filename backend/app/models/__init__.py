"""
Magari AiGENT Database Models
"""

from .user import User, UserRole, UserStatus
from .knowledge_document import KnowledgeDocument, KnowledgeBrain, DocumentSensitivity, DocumentStatus
from .document_chunk import DocumentChunk
from .query_log import QueryLog
from .conversation import Conversation, Message, ConversationStatus, ConversationContext, MessageType, MessageDirection
from .api_source import ApiSource, HttpMethod

__all__ = [
    # User
    "User", "UserRole", "UserStatus",
    # Knowledge
    "KnowledgeDocument", "KnowledgeBrain", "DocumentSensitivity", "DocumentStatus",
    "DocumentChunk",
    "QueryLog",
    # Conversation
    "Conversation", "Message", "ConversationStatus", "ConversationContext", "MessageType", "MessageDirection",
    # API Sources
    "ApiSource", "HttpMethod",
]
