"""
Magari AiGENT Support Ticket Endpoints
"""

import uuid
from datetime import datetime, timezone, date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, case

from app.db.session import get_db
from app.models.user import User
from app.models.support_ticket import SupportTicket, TicketReply, TicketStatus, TicketCategory, TicketPriority
from app.api.v1.deps import get_current_active_user
from app.schemas.support import (
    TicketCreate, TicketUpdate, TicketResponse, TicketDetailResponse,
    TicketListResponse, TicketReplyCreate, TicketReplyResponse,
    TicketStatsResponse,
)

router = APIRouter()


def _generate_ticket_number() -> str:
    now = datetime.now(timezone.utc)
    seq = uuid.uuid4().hex[:4].upper()
    return f"TKT-{now.strftime('%Y%m%d')}-{seq}"


def _ticket_to_response(ticket: SupportTicket, reply_count: int = 0) -> TicketResponse:
    return TicketResponse(
        id=ticket.id,
        ticket_number=ticket.ticket_number,
        customer_name=ticket.customer_name,
        customer_email=ticket.customer_email,
        customer_phone=ticket.customer_phone,
        subject=ticket.subject,
        description=ticket.description,
        category=ticket.category,
        priority=ticket.priority,
        status=ticket.status,
        product_name=ticket.product_name,
        purchase_date=ticket.purchase_date,
        warranty_expiry=ticket.warranty_expiry,
        installation_status=ticket.installation_status,
        installation_date=ticket.installation_date,
        assigned_to_id=ticket.assigned_to_id,
        assigned_to_name=ticket.assigned_to.full_name if ticket.assigned_to else None,
        escalation_reason=ticket.escalation_reason,
        resolution_notes=ticket.resolution_notes,
        resolved_at=ticket.resolved_at,
        reply_count=reply_count,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
    )


@router.post("/tickets", response_model=TicketResponse)
async def create_ticket(
    data: TicketCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    ticket = SupportTicket(
        ticket_number=_generate_ticket_number(),
        customer_name=data.customer_name,
        customer_email=data.customer_email,
        customer_phone=data.customer_phone,
        subject=data.subject,
        description=data.description,
        category=data.category,
        priority=data.priority,
        product_name=data.product_name,
        purchase_date=data.purchase_date,
        warranty_expiry=data.warranty_expiry,
        installation_status=data.installation_status,
        installation_date=data.installation_date,
    )
    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)
    return _ticket_to_response(ticket)


@router.get("/tickets", response_model=TicketListResponse)
async def list_tickets(
    status: str | None = None,
    category: str | None = None,
    priority: str | None = None,
    assigned_to: str | None = None,
    search: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(SupportTicket)
    count_query = select(func.count(SupportTicket.id))

    if status:
        query = query.where(SupportTicket.status == status)
        count_query = count_query.where(SupportTicket.status == status)
    if category:
        query = query.where(SupportTicket.category == category)
        count_query = count_query.where(SupportTicket.category == category)
    if priority:
        query = query.where(SupportTicket.priority == priority)
        count_query = count_query.where(SupportTicket.priority == priority)
    if assigned_to:
        query = query.where(SupportTicket.assigned_to_id == assigned_to)
        count_query = count_query.where(SupportTicket.assigned_to_id == assigned_to)
    if search:
        pattern = f"%{search}%"
        search_filter = SupportTicket.subject.ilike(pattern) | SupportTicket.customer_name.ilike(pattern) | SupportTicket.ticket_number.ilike(pattern)
        query = query.where(search_filter)
        count_query = count_query.where(search_filter)

    total = (await db.execute(count_query)).scalar() or 0

    query = query.order_by(SupportTicket.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    tickets = result.scalars().all()

    # Get reply counts
    reply_counts = {}
    if tickets:
        ticket_ids = [t.id for t in tickets]
        rc_result = await db.execute(
            select(TicketReply.ticket_id, func.count(TicketReply.id))
            .where(TicketReply.ticket_id.in_(ticket_ids))
            .group_by(TicketReply.ticket_id)
        )
        reply_counts = dict(rc_result.all())

    return TicketListResponse(
        items=[_ticket_to_response(t, reply_counts.get(t.id, 0)) for t in tickets],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/stats", response_model=TicketStatsResponse)
async def get_ticket_stats(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    today = date.today()

    # Counts by status
    status_counts = {}
    result = await db.execute(
        select(SupportTicket.status, func.count(SupportTicket.id))
        .group_by(SupportTicket.status)
    )
    for row in result.all():
        status_counts[row[0]] = row[1]

    # Resolved today
    resolved_today = (await db.execute(
        select(func.count(SupportTicket.id)).where(
            SupportTicket.status == TicketStatus.RESOLVED,
            func.date(SupportTicket.resolved_at) == today,
        )
    )).scalar() or 0

    # Avg resolution time (hours) for resolved tickets
    avg_hours = (await db.execute(
        select(func.avg(
            func.extract('epoch', SupportTicket.resolved_at - SupportTicket.created_at) / 3600
        )).where(SupportTicket.resolved_at.isnot(None))
    )).scalar()

    # By category
    cat_result = await db.execute(
        select(SupportTicket.category, func.count(SupportTicket.id))
        .group_by(SupportTicket.category)
    )
    by_category = {row[0]: row[1] for row in cat_result.all()}

    return TicketStatsResponse(
        open_count=status_counts.get(TicketStatus.OPEN, 0),
        in_progress_count=status_counts.get(TicketStatus.IN_PROGRESS, 0),
        escalated_count=status_counts.get(TicketStatus.ESCALATED, 0),
        resolved_today=resolved_today,
        avg_resolution_hours=round(avg_hours, 1) if avg_hours else None,
        by_category=by_category,
    )


@router.get("/tickets/{ticket_id}", response_model=TicketDetailResponse)
async def get_ticket(
    ticket_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy.orm import selectinload

    result = await db.execute(
        select(SupportTicket)
        .options(selectinload(SupportTicket.replies), selectinload(SupportTicket.assigned_to))
        .where(SupportTicket.id == ticket_id)
    )
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    base = _ticket_to_response(ticket, len(ticket.replies))
    replies = []
    for r in ticket.replies:
        user_name = None
        if r.user_id:
            u_result = await db.execute(select(User.full_name).where(User.id == r.user_id))
            user_name = u_result.scalar()
        replies.append(TicketReplyResponse(
            id=r.id,
            ticket_id=r.ticket_id,
            user_id=r.user_id,
            content=r.content,
            is_ai_generated=r.is_ai_generated,
            is_internal_note=r.is_internal_note,
            attachments=r.attachments,
            created_at=r.created_at,
            user_name=user_name,
        ))

    return TicketDetailResponse(**base.model_dump(), replies=replies)


@router.put("/tickets/{ticket_id}", response_model=TicketResponse)
async def update_ticket(
    ticket_id: str,
    data: TicketUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(SupportTicket).where(SupportTicket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(ticket, key, value)

    # Auto-set resolved_at when status changes to resolved
    if data.status == TicketStatus.RESOLVED and not ticket.resolved_at:
        ticket.resolved_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(ticket)
    return _ticket_to_response(ticket)


@router.post("/tickets/{ticket_id}/replies", response_model=TicketReplyResponse)
async def add_reply(
    ticket_id: str,
    data: TicketReplyCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(SupportTicket).where(SupportTicket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    reply = TicketReply(
        ticket_id=ticket.id,
        user_id=current_user.id,
        content=data.content,
        is_internal_note=data.is_internal_note,
    )
    db.add(reply)

    # Auto-advance status
    if ticket.status == TicketStatus.OPEN:
        ticket.status = TicketStatus.IN_PROGRESS

    await db.commit()
    await db.refresh(reply)

    return TicketReplyResponse(
        id=reply.id,
        ticket_id=reply.ticket_id,
        user_id=reply.user_id,
        content=reply.content,
        is_ai_generated=reply.is_ai_generated,
        is_internal_note=reply.is_internal_note,
        attachments=reply.attachments,
        created_at=reply.created_at,
        user_name=current_user.full_name,
    )


@router.post("/tickets/{ticket_id}/escalate", response_model=TicketResponse)
async def escalate_ticket(
    ticket_id: str,
    reason: str = Query(..., min_length=1),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(SupportTicket).where(SupportTicket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket.status = TicketStatus.ESCALATED
    ticket.escalation_reason = reason
    ticket.priority = TicketPriority.URGENT

    await db.commit()
    await db.refresh(ticket)
    return _ticket_to_response(ticket)


@router.post("/tickets/{ticket_id}/ai-suggest")
async def ai_suggest_reply(
    ticket_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Use RAG to suggest a reply based on SOPs and materials brains."""
    from app.services.rag.knowledge_service import knowledge_service

    result = await db.execute(select(SupportTicket).where(SupportTicket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    # Build context query from ticket
    query_text = f"{ticket.subject}. {ticket.description}"
    if ticket.product_name:
        query_text += f" Product: {ticket.product_name}"

    # Try SOPs brain first, then product brain
    suggestions = []
    for brain in ["sops", "product"]:
        try:
            result = await knowledge_service.query(query_text=query_text, brain=brain, db=db)
            if result.answer and result.confidence > 0.3:
                suggestions.append({
                    "brain": brain,
                    "suggestion": result.answer,
                    "confidence": result.confidence,
                    "citations": [
                        {
                            "document_title": c.document_title,
                            "page_number": c.page_number,
                            "content_snippet": c.content_snippet[:200],
                        }
                        for c in result.citations[:3]
                    ],
                })
        except Exception:
            continue

    if not suggestions:
        return {"suggestion": "No relevant information found in the knowledge base for this ticket.", "citations": []}

    # Return best suggestion
    best = max(suggestions, key=lambda s: s["confidence"])
    return {
        "suggestion": best["suggestion"],
        "confidence": best["confidence"],
        "brain": best["brain"],
        "citations": best["citations"],
    }
