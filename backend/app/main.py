"""
Magari AiGENT - Private AI Knowledge Assistant

FastAPI application entry point with production-ready middleware stack.
"""

import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import AsyncGenerator

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.db.session import init_db, close_db
from app.db.redis import close_redis
from app.api.v1.router import api_router
from app.middleware.request_context import RequestContextMiddleware
from app.middleware.logging_middleware import LoggingMiddleware
from app.middleware.error_handler import MagariException, http_exception_handler


def configure_logging() -> None:
    """Configure structured logging with structlog"""
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer() if settings.is_production else structlog.dev.ConsoleRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    log_level = logging.WARNING if settings.is_production else logging.DEBUG
    logging.basicConfig(
        format="%(message)s",
        level=log_level,
    )


startup_time: datetime = datetime.now(timezone.utc)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan events"""
    configure_logging()
    logger = structlog.get_logger()
    logger.info(
        "Starting Magari AiGENT",
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
    )

    # Initialize database
    try:
        await init_db()
        logger.info("Database initialized")
    except Exception as e:
        logger.error("Database initialization failed", error=str(e))
        raise

    # Check Ollama connectivity
    try:
        from app.services.llm.ollama_client import ollama_client
        healthy = await ollama_client.health_check()
        if healthy:
            logger.info("Ollama LLM service connected", url=settings.OLLAMA_BASE_URL)
        else:
            logger.warning("Ollama LLM service not reachable", url=settings.OLLAMA_BASE_URL)
    except Exception as e:
        logger.warning("Ollama health check failed", error=str(e))

    # Build BM25 index from existing chunks
    try:
        from app.db.session import AsyncSessionLocal
        from app.services.rag.knowledge_service import knowledge_service
        async with AsyncSessionLocal() as db:
            await knowledge_service.rebuild_bm25_index(db)
            logger.info("BM25 index built on startup")
    except Exception as e:
        logger.warning("BM25 index build failed on startup", error=str(e))

    yield

    # Shutdown
    logger.info("Shutting down Magari AiGENT")
    await close_db()
    await close_redis()
    logger.info("Connections closed")


def create_application() -> FastAPI:
    """Create and configure the FastAPI application"""
    docs_url = "/docs" if not settings.is_production else None
    redoc_url = "/redoc" if not settings.is_production else None
    openapi_url = "/openapi.json" if not settings.is_production else None

    app = FastAPI(
        title=settings.APP_NAME,
        description="Private AI Knowledge Assistant for Magari Premium Furniture",
        version=settings.APP_VERSION,
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
        lifespan=lifespan,
    )

    # Middleware stack
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    # Exception handlers
    app.add_exception_handler(MagariException, http_exception_handler)

    # Include API router
    app.include_router(api_router, prefix="/api/v1")

    # Serve extracted document images as static files
    import os
    os.makedirs(settings.DOCUMENT_STORE_DIR, exist_ok=True)
    app.mount(
        "/static/documents",
        StaticFiles(directory=settings.DOCUMENT_STORE_DIR),
        name="documents",
    )

    return app


app = create_application()


@app.get("/health", tags=["Health"])
async def health_check():
    """Basic health check endpoint"""
    uptime = (datetime.now(timezone.utc) - startup_time).total_seconds()
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "uptime_seconds": round(uptime, 2),
    }


@app.get("/ready", tags=["Health"])
async def readiness_check():
    """Readiness check"""
    return {"status": "ready"}


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint"""
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs" if not settings.is_production else "disabled",
        "health": "/health",
        "api": "/api/v1",
    }
