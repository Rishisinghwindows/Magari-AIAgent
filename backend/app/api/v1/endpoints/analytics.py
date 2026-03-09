"""
Magari AiGENT Analytics Endpoints
"""

from typing import Optional
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db.session import get_db
from app.models.user import User
from app.models.query_log import QueryLog
from app.models.knowledge_document import KnowledgeDocument, DocumentStatus
from app.api.v1.deps import get_current_active_user, require_leadership

router = APIRouter()


@router.get("/usage")
async def get_usage_analytics(
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(require_leadership),
    db: AsyncSession = Depends(get_db),
):
    """Get query volume and usage analytics."""
    since = datetime.now(timezone.utc) - timedelta(days=days)

    total_queries = (await db.execute(
        select(func.count()).where(QueryLog.created_at >= since)
    )).scalar() or 0

    avg_response_time = (await db.execute(
        select(func.avg(QueryLog.response_time_ms)).where(QueryLog.created_at >= since)
    )).scalar()

    avg_confidence = (await db.execute(
        select(func.avg(QueryLog.response_confidence)).where(QueryLog.created_at >= since)
    )).scalar()

    # Top brains
    brain_usage = (await db.execute(
        select(QueryLog.query_brain, func.count().label("count"))
        .where(QueryLog.created_at >= since, QueryLog.query_brain.isnot(None))
        .group_by(QueryLog.query_brain)
        .order_by(func.count().desc())
    )).all()

    return {
        "period_days": days,
        "total_queries": total_queries,
        "avg_response_time_ms": round(float(avg_response_time), 1) if avg_response_time else None,
        "avg_confidence": round(float(avg_confidence), 3) if avg_confidence else None,
        "brain_usage": [{"brain": b, "count": c} for b, c in brain_usage],
    }


@router.get("/brains")
async def get_brain_analytics(
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(require_leadership),
    db: AsyncSession = Depends(get_db),
):
    """Get per-brain usage stats."""
    since = datetime.now(timezone.utc) - timedelta(days=days)

    brain_stats = (await db.execute(
        select(
            QueryLog.query_brain,
            func.count().label("query_count"),
            func.avg(QueryLog.response_confidence).label("avg_confidence"),
            func.avg(QueryLog.response_time_ms).label("avg_response_time"),
        )
        .where(QueryLog.created_at >= since, QueryLog.query_brain.isnot(None))
        .group_by(QueryLog.query_brain)
    )).all()

    return {
        "period_days": days,
        "brains": [
            {
                "brain": row[0],
                "query_count": row[1],
                "avg_confidence": round(float(row[2]), 3) if row[2] else None,
                "avg_response_time_ms": round(float(row[3]), 1) if row[3] else None,
            }
            for row in brain_stats
        ],
    }


@router.get("/quality")
async def get_quality_analytics(
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(require_leadership),
    db: AsyncSession = Depends(get_db),
):
    """Get response quality metrics."""
    since = datetime.now(timezone.utc) - timedelta(days=days)

    # Confidence distribution
    high_conf = (await db.execute(
        select(func.count()).where(
            QueryLog.created_at >= since,
            QueryLog.response_confidence >= 0.8,
        )
    )).scalar() or 0

    medium_conf = (await db.execute(
        select(func.count()).where(
            QueryLog.created_at >= since,
            QueryLog.response_confidence >= 0.5,
            QueryLog.response_confidence < 0.8,
        )
    )).scalar() or 0

    low_conf = (await db.execute(
        select(func.count()).where(
            QueryLog.created_at >= since,
            QueryLog.response_confidence < 0.5,
        )
    )).scalar() or 0

    # User ratings
    avg_rating = (await db.execute(
        select(func.avg(QueryLog.user_rating)).where(
            QueryLog.created_at >= since,
            QueryLog.user_rating.isnot(None),
        )
    )).scalar()

    rated_count = (await db.execute(
        select(func.count()).where(
            QueryLog.created_at >= since,
            QueryLog.user_rating.isnot(None),
        )
    )).scalar() or 0

    return {
        "period_days": days,
        "confidence_distribution": {
            "high": high_conf,
            "medium": medium_conf,
            "low": low_conf,
        },
        "user_ratings": {
            "average": round(float(avg_rating), 2) if avg_rating else None,
            "total_rated": rated_count,
        },
    }
