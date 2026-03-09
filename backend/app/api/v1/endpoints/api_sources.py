"""
Magari AiGENT API Sources Endpoints

CRUD for managing external REST API integrations.
"""

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.models.api_source import ApiSource, HttpMethod
from app.models.user import User
from app.api.v1.deps import get_current_active_user, require_admin
from app.schemas.api_source import (
    ApiSourceCreate,
    ApiSourceUpdate,
    ApiSourceResponse,
    ApiSourceTestRequest,
    ApiSourceTestResponse,
    _slugify,
)

router = APIRouter()


@router.post("", response_model=ApiSourceResponse, status_code=status.HTTP_201_CREATED)
async def create_api_source(
    payload: ApiSourceCreate,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Register a new external API source (admin only)."""
    slug = _slugify(payload.name)

    # Check slug uniqueness
    existing = await db.execute(select(ApiSource).where(ApiSource.slug == slug))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"An API source with slug '{slug}' already exists",
        )

    api_source = ApiSource(
        name=payload.name,
        slug=slug,
        description=payload.description,
        base_url=payload.base_url,
        method=HttpMethod(payload.method),
        headers=payload.headers,
        query_template=payload.query_template,
        timeout_seconds=payload.timeout_seconds,
        created_by_id=admin.id,
    )
    db.add(api_source)
    await db.flush()
    await db.refresh(api_source)
    return api_source


@router.get("", response_model=List[ApiSourceResponse])
async def list_api_sources(
    active_only: bool = True,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List registered API sources. Any authenticated user can view."""
    query = select(ApiSource).order_by(ApiSource.name)
    if active_only:
        query = query.where(ApiSource.is_active == True)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{source_id}", response_model=ApiSourceResponse)
async def get_api_source(
    source_id: uuid.UUID,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a single API source by ID."""
    result = await db.execute(select(ApiSource).where(ApiSource.id == source_id))
    api_source = result.scalar_one_or_none()
    if not api_source:
        raise HTTPException(status_code=404, detail="API source not found")
    return api_source


@router.put("/{source_id}", response_model=ApiSourceResponse)
async def update_api_source(
    source_id: uuid.UUID,
    payload: ApiSourceUpdate,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update an API source (admin only)."""
    result = await db.execute(select(ApiSource).where(ApiSource.id == source_id))
    api_source = result.scalar_one_or_none()
    if not api_source:
        raise HTTPException(status_code=404, detail="API source not found")

    update_data = payload.model_dump(exclude_unset=True)

    # If name changes, re-generate slug
    if "name" in update_data:
        new_slug = _slugify(update_data["name"])
        if new_slug != api_source.slug:
            dup = await db.execute(select(ApiSource).where(ApiSource.slug == new_slug))
            if dup.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"An API source with slug '{new_slug}' already exists",
                )
            api_source.slug = new_slug

    if "method" in update_data and update_data["method"] is not None:
        update_data["method"] = HttpMethod(update_data["method"])

    for field, value in update_data.items():
        if field == "method":
            setattr(api_source, field, value)
        elif hasattr(api_source, field):
            setattr(api_source, field, value)

    await db.flush()
    await db.refresh(api_source)
    return api_source


@router.delete("/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_api_source(
    source_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Delete an API source (admin only)."""
    result = await db.execute(select(ApiSource).where(ApiSource.id == source_id))
    api_source = result.scalar_one_or_none()
    if not api_source:
        raise HTTPException(status_code=404, detail="API source not found")
    await db.delete(api_source)


@router.post("/{source_id}/test", response_model=ApiSourceTestResponse)
async def test_api_source(
    source_id: uuid.UUID,
    payload: ApiSourceTestRequest,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Test an API source with a sample query (admin only)."""
    from app.services.agent.api_service import call_api

    result = await db.execute(select(ApiSource).where(ApiSource.id == source_id))
    api_source = result.scalar_one_or_none()
    if not api_source:
        raise HTTPException(status_code=404, detail="API source not found")

    return await call_api(api_source, payload.query)
