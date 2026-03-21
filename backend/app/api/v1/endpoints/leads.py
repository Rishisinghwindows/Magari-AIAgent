"""
Magari AiGENT Lead Generation Endpoints
"""

import uuid
import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.lead import Lead, LeadInteraction, LeadSource, LeadStatus, InteractionType
from app.api.v1.deps import get_current_active_user, require_role
from app.schemas.lead import (
    LeadCreate, LeadUpdate, LeadResponse, LeadDetailResponse,
    LeadListResponse, LeadInteractionCreate, LeadInteractionResponse,
    LeadPipelineResponse, LeadStatsResponse,
)

router = APIRouter()

require_leads_access = require_role([
    UserRole.SALES, UserRole.LEADERSHIP, UserRole.ADMIN, UserRole.SUPER_ADMIN,
])


def _generate_lead_number() -> str:
    now = datetime.now(timezone.utc)
    seq = uuid.uuid4().hex[:4].upper()
    return f"LD-{now.strftime('%Y%m%d')}-{seq}"


def _lead_to_response(lead: Lead, interaction_count: int = 0) -> LeadResponse:
    return LeadResponse(
        id=lead.id,
        lead_number=lead.lead_number,
        name=lead.name,
        email=lead.email,
        phone=lead.phone,
        company=lead.company,
        source=lead.source,
        status=lead.status,
        score=lead.score,
        score_breakdown=lead.score_breakdown,
        budget_range=lead.budget_range,
        product_interests=lead.product_interests,
        assigned_to_id=lead.assigned_to_id,
        assigned_to_name=lead.assigned_to.full_name if lead.assigned_to else None,
        conversation_id=lead.conversation_id,
        notes=lead.notes,
        lost_reason=lead.lost_reason,
        converted_quote_id=lead.converted_quote_id,
        last_contacted_at=lead.last_contacted_at,
        interaction_count=interaction_count,
        created_at=lead.created_at,
        updated_at=lead.updated_at,
    )


@router.post("", response_model=LeadResponse)
async def create_lead(
    data: LeadCreate,
    current_user: User = Depends(require_leads_access),
    db: AsyncSession = Depends(get_db),
):
    lead = Lead(
        lead_number=_generate_lead_number(),
        name=data.name,
        email=data.email,
        phone=data.phone,
        company=data.company,
        source=data.source,
        budget_range=data.budget_range,
        product_interests=data.product_interests,
        notes=data.notes,
    )
    db.add(lead)
    await db.commit()
    await db.refresh(lead)
    return _lead_to_response(lead)


@router.get("", response_model=LeadListResponse)
async def list_leads(
    status: str | None = None,
    source: str | None = None,
    assigned_to: str | None = None,
    score_min: int | None = None,
    search: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_leads_access),
    db: AsyncSession = Depends(get_db),
):
    query = select(Lead)
    count_query = select(func.count(Lead.id))

    if status:
        query = query.where(Lead.status == status)
        count_query = count_query.where(Lead.status == status)
    if source:
        query = query.where(Lead.source == source)
        count_query = count_query.where(Lead.source == source)
    if assigned_to:
        query = query.where(Lead.assigned_to_id == assigned_to)
        count_query = count_query.where(Lead.assigned_to_id == assigned_to)
    if score_min is not None:
        query = query.where(Lead.score >= score_min)
        count_query = count_query.where(Lead.score >= score_min)
    if search:
        pattern = f"%{search}%"
        search_filter = Lead.name.ilike(pattern) | Lead.email.ilike(pattern) | Lead.lead_number.ilike(pattern) | Lead.company.ilike(pattern)
        query = query.where(search_filter)
        count_query = count_query.where(search_filter)

    total = (await db.execute(count_query)).scalar() or 0

    query = query.order_by(Lead.score.desc(), Lead.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    leads = result.scalars().all()

    # Get interaction counts
    interaction_counts = {}
    if leads:
        ic_result = await db.execute(
            select(LeadInteraction.lead_id, func.count(LeadInteraction.id))
            .where(LeadInteraction.lead_id.in_([l.id for l in leads]))
            .group_by(LeadInteraction.lead_id)
        )
        interaction_counts = dict(ic_result.all())

    return LeadListResponse(
        items=[_lead_to_response(l, interaction_counts.get(l.id, 0)) for l in leads],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/pipeline", response_model=LeadPipelineResponse)
async def get_pipeline(
    current_user: User = Depends(require_leads_access),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Lead).order_by(Lead.score.desc())
    )
    leads = result.scalars().all()

    pipeline = {}
    for status in LeadStatus:
        pipeline[status.value] = []

    for lead in leads:
        status_key = lead.status.value if isinstance(lead.status, LeadStatus) else lead.status
        pipeline.setdefault(status_key, []).append(_lead_to_response(lead))

    return LeadPipelineResponse(pipeline=pipeline, total=len(leads))


@router.get("/stats", response_model=LeadStatsResponse)
async def get_lead_stats(
    current_user: User = Depends(require_leads_access),
    db: AsyncSession = Depends(get_db),
):
    # Status counts
    status_counts = {}
    result = await db.execute(
        select(Lead.status, func.count(Lead.id)).group_by(Lead.status)
    )
    for row in result.all():
        status_counts[row[0]] = row[1]

    total = sum(status_counts.values())
    converted = status_counts.get(LeadStatus.CONVERTED, 0) + status_counts.get("converted", 0)
    lost = status_counts.get(LeadStatus.LOST, 0) + status_counts.get("lost", 0)

    # Avg score
    avg_score = (await db.execute(select(func.avg(Lead.score)))).scalar() or 0

    # By source
    src_result = await db.execute(
        select(Lead.source, func.count(Lead.id)).group_by(Lead.source)
    )
    by_source = {row[0]: row[1] for row in src_result.all()}

    conversion_rate = (converted / total * 100) if total > 0 else 0

    return LeadStatsResponse(
        total_leads=total,
        new_leads=status_counts.get(LeadStatus.NEW, 0) + status_counts.get("new", 0),
        qualified_leads=status_counts.get(LeadStatus.QUALIFIED, 0) + status_counts.get("qualified", 0),
        converted_leads=converted,
        lost_leads=lost,
        conversion_rate=round(conversion_rate, 1),
        avg_score=round(float(avg_score), 1),
        by_source=by_source,
    )


@router.get("/{lead_id}", response_model=LeadDetailResponse)
async def get_lead(
    lead_id: str,
    current_user: User = Depends(require_leads_access),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy.orm import selectinload

    result = await db.execute(
        select(Lead)
        .options(selectinload(Lead.interactions), selectinload(Lead.assigned_to))
        .where(Lead.id == lead_id)
    )
    lead = result.scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    base = _lead_to_response(lead, len(lead.interactions))
    interactions = []
    for i in lead.interactions:
        performed_name = None
        if i.performed_by_id:
            u_result = await db.execute(select(User.full_name).where(User.id == i.performed_by_id))
            performed_name = u_result.scalar()
        interactions.append(LeadInteractionResponse(
            id=i.id,
            lead_id=i.lead_id,
            interaction_type=i.interaction_type,
            content=i.content,
            performed_by_id=i.performed_by_id,
            performed_by_name=performed_name,
            extra_data=i.extra_data,
            created_at=i.created_at,
        ))

    return LeadDetailResponse(**base.model_dump(), interactions=interactions)


@router.put("/{lead_id}", response_model=LeadResponse)
async def update_lead(
    lead_id: str,
    data: LeadUpdate,
    current_user: User = Depends(require_leads_access),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Lead).where(Lead.id == lead_id))
    lead = result.scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    old_status = lead.status
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(lead, key, value)

    # Log status change as interaction
    if data.status and data.status != old_status:
        interaction = LeadInteraction(
            lead_id=lead.id,
            interaction_type=InteractionType.STATUS_CHANGE,
            content=f"Status changed from {old_status} to {data.status.value}",
            performed_by_id=current_user.id,
        )
        db.add(interaction)

    await db.commit()
    await db.refresh(lead)
    return _lead_to_response(lead)


@router.post("/{lead_id}/interactions", response_model=LeadInteractionResponse)
async def add_interaction(
    lead_id: str,
    data: LeadInteractionCreate,
    current_user: User = Depends(require_leads_access),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Lead).where(Lead.id == lead_id))
    lead = result.scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    interaction = LeadInteraction(
        lead_id=lead.id,
        interaction_type=data.interaction_type,
        content=data.content,
        performed_by_id=current_user.id,
        extra_data=data.extra_data,
    )
    db.add(interaction)

    # Update last contacted
    if data.interaction_type in (InteractionType.EMAIL, InteractionType.CALL, InteractionType.MEETING):
        lead.last_contacted_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(interaction)

    return LeadInteractionResponse(
        id=interaction.id,
        lead_id=interaction.lead_id,
        interaction_type=interaction.interaction_type,
        content=interaction.content,
        performed_by_id=interaction.performed_by_id,
        performed_by_name=current_user.full_name,
        extra_data=interaction.extra_data,
        created_at=interaction.created_at,
    )


@router.post("/{lead_id}/score")
async def ai_score_lead(
    lead_id: str,
    current_user: User = Depends(require_leads_access),
    db: AsyncSession = Depends(get_db),
):
    """AI re-score a lead based on interactions and profile."""
    from app.services.llm.llm_service import llm_service
    from sqlalchemy.orm import selectinload

    result = await db.execute(
        select(Lead).options(selectinload(Lead.interactions)).where(Lead.id == lead_id)
    )
    lead = result.scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    # Build scoring context
    interactions_text = "\n".join([
        f"- [{i.interaction_type.value}] {i.content[:200]}"
        for i in lead.interactions[:20]
    ])

    prompt = (
        f"Score this sales lead 0-100 based on purchase likelihood.\n\n"
        f"Name: {lead.name}\n"
        f"Company: {lead.company or 'N/A'}\n"
        f"Source: {lead.source.value}\n"
        f"Budget: {lead.budget_range or 'Unknown'}\n"
        f"Product interests: {json.dumps(lead.product_interests) if lead.product_interests else 'None'}\n"
        f"Interactions ({len(lead.interactions)}):\n{interactions_text or 'None'}\n\n"
        f'Return JSON: {{"score": 0-100, "breakdown": {{"engagement": 0-25, "budget_fit": 0-25, "intent_signals": 0-25, "recency": 0-25}}, "reasoning": "..."}}'
    )

    try:
        result = await llm_service.client.generate(prompt=prompt, temperature=0.2, format="json")
        parsed = json.loads(result.get("response", "{}"))
        new_score = min(100, max(0, int(parsed.get("score", lead.score))))
        breakdown = parsed.get("breakdown", {})
        reasoning = parsed.get("reasoning", "")
    except Exception:
        return {"score": lead.score, "message": "AI scoring failed, score unchanged"}

    lead.score = new_score
    lead.score_breakdown = breakdown

    # Log the scoring
    interaction = LeadInteraction(
        lead_id=lead.id,
        interaction_type=InteractionType.AI_SCORED,
        content=f"AI scored: {new_score}/100. {reasoning}",
        extra_data={"score": new_score, "breakdown": breakdown},
    )
    db.add(interaction)

    await db.commit()
    return {"score": new_score, "breakdown": breakdown, "reasoning": reasoning}


@router.post("/{lead_id}/assign", response_model=LeadResponse)
async def assign_lead(
    lead_id: str,
    assigned_to_id: str = Query(...),
    current_user: User = Depends(require_leads_access),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Lead).where(Lead.id == lead_id))
    lead = result.scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    # Verify assignee exists
    assignee = (await db.execute(select(User).where(User.id == assigned_to_id))).scalar_one_or_none()
    if not assignee:
        raise HTTPException(status_code=404, detail="Assignee not found")

    lead.assigned_to_id = assignee.id

    interaction = LeadInteraction(
        lead_id=lead.id,
        interaction_type=InteractionType.STATUS_CHANGE,
        content=f"Assigned to {assignee.full_name}",
        performed_by_id=current_user.id,
    )
    db.add(interaction)

    await db.commit()
    await db.refresh(lead)
    return _lead_to_response(lead)


@router.post("/{lead_id}/convert")
async def convert_lead(
    lead_id: str,
    current_user: User = Depends(require_leads_access),
    db: AsyncSession = Depends(get_db),
):
    """Convert a lead to a draft quote."""
    from app.models.quote import Quote, QuoteStatus

    result = await db.execute(select(Lead).where(Lead.id == lead_id))
    lead = result.scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    if lead.status == LeadStatus.CONVERTED:
        raise HTTPException(status_code=400, detail="Lead already converted")

    # Create draft quote
    now = datetime.now(timezone.utc)
    seq = uuid.uuid4().hex[:4].upper()
    quote = Quote(
        quote_number=f"QT-{now.strftime('%Y%m%d')}-{seq}",
        title=f"Quote for {lead.name}",
        customer_name=lead.name,
        customer_email=lead.email,
        customer_phone=lead.phone,
        created_by_id=current_user.id,
    )
    db.add(quote)
    await db.flush()

    lead.status = LeadStatus.CONVERTED
    lead.converted_quote_id = quote.id

    interaction = LeadInteraction(
        lead_id=lead.id,
        interaction_type=InteractionType.STATUS_CHANGE,
        content=f"Converted to quote {quote.quote_number}",
        performed_by_id=current_user.id,
    )
    db.add(interaction)

    await db.commit()
    return {"detail": "Lead converted", "quote_id": str(quote.id), "quote_number": quote.quote_number}


async def maybe_capture_lead(
    message: str,
    response: str,
    conversation_id: str | None,
    db: AsyncSession,
):
    """Background function: analyze chat for purchase intent and auto-create lead."""
    from app.services.llm.llm_service import llm_service

    prompt = (
        f"Analyze this furniture chat for purchase intent. Return JSON.\n\n"
        f"Customer: {message}\n"
        f"Agent: {response[:500]}\n\n"
        f'Return: {{"has_intent": true/false, "score": 0-100, "name": "...", "interests": ["product1"], "reasoning": "..."}}\n'
        f"Only set has_intent=true if score > 40."
    )

    try:
        result = await llm_service.client.generate(prompt=prompt, temperature=0.2, format="json")
        parsed = json.loads(result.get("response", "{}"))

        if not parsed.get("has_intent") or parsed.get("score", 0) <= 40:
            return

        # Check for existing lead with same conversation
        if conversation_id:
            existing = (await db.execute(
                select(Lead).where(Lead.conversation_id == conversation_id)
            )).scalar_one_or_none()
            if existing:
                # Update score if higher
                if parsed.get("score", 0) > existing.score:
                    existing.score = parsed["score"]
                    existing.product_interests = parsed.get("interests")
                    await db.commit()
                return

        # Create new lead
        lead = Lead(
            lead_number=_generate_lead_number(),
            name=parsed.get("name", "Chat Visitor"),
            source=LeadSource.CHAT,
            score=min(100, max(0, int(parsed.get("score", 50)))),
            product_interests=parsed.get("interests"),
            conversation_id=uuid.UUID(conversation_id) if conversation_id else None,
        )
        db.add(lead)

        interaction = LeadInteraction(
            lead_id=lead.id,
            interaction_type=InteractionType.AI_SCORED,
            content=f"Auto-captured from chat. {parsed.get('reasoning', '')}",
            extra_data={"score": lead.score, "interests": lead.product_interests},
        )
        db.add(interaction)
        await db.commit()
    except Exception:
        pass  # Lead capture is best-effort
