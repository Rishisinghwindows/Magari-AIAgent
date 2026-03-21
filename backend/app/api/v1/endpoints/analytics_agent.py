"""
Magari AiGENT On-Demand Analytics Agent Endpoints
"""

import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db.session import get_db
from app.models.user import User
from app.models.saved_query import SavedQuery
from app.api.v1.deps import require_leadership
from app.schemas.analytics_agent import (
    NLQueryRequest, NLQueryResponse, SavedQueryCreate,
    SavedQueryResponse, SavedQueryListResponse,
)

router = APIRouter()


@router.post("/query", response_model=NLQueryResponse)
async def nl_query(
    data: NLQueryRequest,
    current_user: User = Depends(require_leadership),
    db: AsyncSession = Depends(get_db),
):
    """Execute a natural language analytics query."""
    from app.services.llm.llm_service import llm_service
    from app.services.analytics.query_builder import (
        parse_nl_to_query_spec, validate_spec, execute_safe_query, format_results
    )

    start = time.time()

    # Step 1: Parse NL to query spec
    spec = await parse_nl_to_query_spec(data.query, llm_service)
    if not spec or not spec.get("table"):
        return NLQueryResponse(
            summary="I couldn't understand the query. Try asking about tickets, quotes, leads, documents, or conversations.",
            tables_queried=[],
            processing_time_ms=int((time.time() - start) * 1000),
        )

    # Step 2: Validate against allowlist
    valid, error = validate_spec(spec)
    if not valid:
        return NLQueryResponse(
            summary=f"Query validation failed: {error}. Please rephrase.",
            tables_queried=[spec.get("table", "unknown")],
            processing_time_ms=int((time.time() - start) * 1000),
        )

    # Step 3: Execute safe query
    try:
        rows = await execute_safe_query(spec, db)
    except Exception as e:
        return NLQueryResponse(
            summary=f"Query execution error. Please try a simpler question.",
            tables_queried=[spec["table"]],
            processing_time_ms=int((time.time() - start) * 1000),
        )

    # Step 4: Format results with LLM
    formatted = await format_results(rows, spec, data.query, llm_service)

    elapsed = int((time.time() - start) * 1000)

    return NLQueryResponse(
        summary=formatted["summary"],
        data_table=formatted.get("data_table"),
        chart_config=formatted.get("chart_config"),
        tables_queried=[spec["table"]],
        processing_time_ms=elapsed,
        query_type=formatted.get("query_type", "summary"),
    )


@router.post("/saved-queries", response_model=SavedQueryResponse)
async def save_query(
    data: SavedQueryCreate,
    current_user: User = Depends(require_leadership),
    db: AsyncSession = Depends(get_db),
):
    saved = SavedQuery(
        title=data.title,
        description=data.description,
        natural_language_query=data.natural_language_query,
        query_type=data.query_type,
        is_pinned=data.is_pinned,
        created_by_id=current_user.id,
    )
    db.add(saved)
    await db.commit()
    await db.refresh(saved)
    return SavedQueryResponse.model_validate(saved)


@router.get("/saved-queries", response_model=SavedQueryListResponse)
async def list_saved_queries(
    current_user: User = Depends(require_leadership),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(SavedQuery)
        .where(SavedQuery.created_by_id == current_user.id)
        .order_by(SavedQuery.is_pinned.desc(), SavedQuery.created_at.desc())
    )
    queries = result.scalars().all()
    return SavedQueryListResponse(
        items=[SavedQueryResponse.model_validate(q) for q in queries],
        total=len(queries),
    )


@router.delete("/saved-queries/{query_id}")
async def delete_saved_query(
    query_id: str,
    current_user: User = Depends(require_leadership),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(SavedQuery).where(SavedQuery.id == query_id, SavedQuery.created_by_id == current_user.id)
    )
    saved = result.scalar_one_or_none()
    if not saved:
        raise HTTPException(status_code=404, detail="Saved query not found")

    await db.delete(saved)
    await db.commit()
    return {"detail": "Saved query deleted"}


@router.post("/saved-queries/{query_id}/run", response_model=NLQueryResponse)
async def run_saved_query(
    query_id: str,
    current_user: User = Depends(require_leadership),
    db: AsyncSession = Depends(get_db),
):
    """Re-run a saved query."""
    result = await db.execute(
        select(SavedQuery).where(SavedQuery.id == query_id, SavedQuery.created_by_id == current_user.id)
    )
    saved = result.scalar_one_or_none()
    if not saved:
        raise HTTPException(status_code=404, detail="Saved query not found")

    # Execute via the main query endpoint logic
    from app.services.llm.llm_service import llm_service
    from app.services.analytics.query_builder import (
        parse_nl_to_query_spec, validate_spec, execute_safe_query, format_results
    )

    start = time.time()
    spec = await parse_nl_to_query_spec(saved.natural_language_query, llm_service)

    if not spec or not spec.get("table"):
        return NLQueryResponse(
            summary="Could not re-parse the saved query.",
            tables_queried=[],
            processing_time_ms=int((time.time() - start) * 1000),
        )

    valid, error = validate_spec(spec)
    if not valid:
        return NLQueryResponse(
            summary=f"Validation failed: {error}",
            tables_queried=[spec.get("table", "unknown")],
            processing_time_ms=int((time.time() - start) * 1000),
        )

    try:
        rows = await execute_safe_query(spec, db)
    except Exception:
        return NLQueryResponse(
            summary="Query execution error.",
            tables_queried=[spec["table"]],
            processing_time_ms=int((time.time() - start) * 1000),
        )

    formatted = await format_results(rows, spec, saved.natural_language_query, llm_service)
    elapsed = int((time.time() - start) * 1000)

    # Cache results
    saved.result_cache = {"summary": formatted["summary"], "data_table": formatted.get("data_table")}
    saved.cached_at = datetime.now(timezone.utc)
    saved.target_tables = [spec["table"]]
    await db.commit()

    return NLQueryResponse(
        summary=formatted["summary"],
        data_table=formatted.get("data_table"),
        chart_config=formatted.get("chart_config"),
        tables_queried=[spec["table"]],
        processing_time_ms=elapsed,
        query_type=formatted.get("query_type", "summary"),
    )
