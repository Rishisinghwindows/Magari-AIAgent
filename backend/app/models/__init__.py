"""
Magari AiGENT Database Models
"""

from .user import User, UserRole, UserStatus
from .knowledge_document import KnowledgeDocument, KnowledgeBrain, DocumentSensitivity, DocumentStatus
from .document_chunk import DocumentChunk
from .query_log import QueryLog
from .conversation import Conversation, Message, ConversationStatus, ConversationContext, MessageType, MessageDirection
from .api_source import ApiSource, HttpMethod
from .support_ticket import SupportTicket, TicketReply, TicketCategory, TicketPriority, TicketStatus, InstallationStatus
from .quote import Quote, QuoteLineItem, QuoteStatus
from .lead import Lead, LeadInteraction, LeadSource, LeadStatus, InteractionType
from .saved_query import SavedQuery, QueryType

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
    # Support Tickets
    "SupportTicket", "TicketReply", "TicketCategory", "TicketPriority", "TicketStatus", "InstallationStatus",
    # Quotes
    "Quote", "QuoteLineItem", "QuoteStatus",
    # Leads
    "Lead", "LeadInteraction", "LeadSource", "LeadStatus", "InteractionType",
    # Saved Queries
    "SavedQuery", "QueryType",
]
