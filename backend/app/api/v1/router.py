"""
Magari AiGENT API Router

Aggregates all v1 endpoint routers.
"""

from fastapi import APIRouter

from app.api.v1.endpoints import auth, users, chat, knowledge, analytics, api_sources
from app.api.v1.endpoints import support, quotes, leads, analytics_agent

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(chat.router, prefix="/chat", tags=["Chat"])
api_router.include_router(knowledge.router, prefix="/knowledge", tags=["Knowledge Base"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
api_router.include_router(api_sources.router, prefix="/api-sources", tags=["API Sources"])
api_router.include_router(support.router, prefix="/support", tags=["Support Tickets"])
api_router.include_router(quotes.router, prefix="/quotes", tags=["Quotes & BOQ"])
api_router.include_router(leads.router, prefix="/leads", tags=["Leads"])
api_router.include_router(analytics_agent.router, prefix="/analytics-agent", tags=["Analytics Agent"])
