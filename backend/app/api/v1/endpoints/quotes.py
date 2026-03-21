"""
Magari AiGENT Quote & BOQ Endpoints
"""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.quote import Quote, QuoteLineItem, QuoteStatus
from app.api.v1.deps import get_current_active_user, require_role
from app.schemas.quote import (
    QuoteCreate, QuoteUpdate, QuoteResponse, QuoteDetailResponse,
    QuoteListResponse, LineItemCreate, LineItemUpdate, LineItemResponse,
    AIBuildRequest,
)

router = APIRouter()

# Roles that can access quotes
require_quotes_access = require_role([
    UserRole.SALES, UserRole.DESIGN, UserRole.OPERATIONS,
    UserRole.LEADERSHIP, UserRole.ADMIN, UserRole.SUPER_ADMIN,
])


def _generate_quote_number() -> str:
    now = datetime.now(timezone.utc)
    seq = uuid.uuid4().hex[:4].upper()
    return f"QT-{now.strftime('%Y%m%d')}-{seq}"


def _quote_to_response(quote: Quote, item_count: int = 0) -> QuoteResponse:
    return QuoteResponse(
        id=quote.id,
        quote_number=quote.quote_number,
        title=quote.title,
        customer_name=quote.customer_name,
        customer_email=quote.customer_email,
        customer_phone=quote.customer_phone,
        customer_address=quote.customer_address,
        status=quote.status,
        subtotal=quote.subtotal,
        discount_percent=quote.discount_percent,
        tax_percent=quote.tax_percent,
        total_amount=quote.total_amount,
        notes=quote.notes,
        valid_until=quote.valid_until,
        created_by_id=quote.created_by_id,
        created_by_name=quote.created_by.full_name if quote.created_by else None,
        item_count=item_count,
        created_at=quote.created_at,
        updated_at=quote.updated_at,
    )


@router.post("", response_model=QuoteDetailResponse)
async def create_quote(
    data: QuoteCreate,
    current_user: User = Depends(require_quotes_access),
    db: AsyncSession = Depends(get_db),
):
    quote = Quote(
        quote_number=_generate_quote_number(),
        title=data.title,
        customer_name=data.customer_name,
        customer_email=data.customer_email,
        customer_phone=data.customer_phone,
        customer_address=data.customer_address,
        discount_percent=data.discount_percent,
        tax_percent=data.tax_percent,
        notes=data.notes,
        valid_until=data.valid_until,
        created_by_id=current_user.id,
    )
    db.add(quote)
    await db.flush()

    # Add line items
    for i, item_data in enumerate(data.line_items):
        item = QuoteLineItem(
            quote_id=quote.id,
            product_name=item_data.product_name,
            product_reference=item_data.product_reference,
            description=item_data.description,
            dimensions=item_data.dimensions,
            material=item_data.material,
            quantity=item_data.quantity,
            unit_price=item_data.unit_price,
            total_price=item_data.quantity * item_data.unit_price,
            sort_order=item_data.sort_order or i,
        )
        db.add(item)
        quote.line_items.append(item)

    quote.recalculate_totals()
    await db.commit()
    await db.refresh(quote)

    # Reload with line items
    result = await db.execute(
        select(Quote).options(selectinload(Quote.line_items), selectinload(Quote.created_by))
        .where(Quote.id == quote.id)
    )
    quote = result.scalar_one()

    base = _quote_to_response(quote, len(quote.line_items))
    items = [LineItemResponse.model_validate(item) for item in quote.line_items]
    return QuoteDetailResponse(**base.model_dump(), line_items=items)


@router.get("", response_model=QuoteListResponse)
async def list_quotes(
    status: str | None = None,
    search: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_quotes_access),
    db: AsyncSession = Depends(get_db),
):
    query = select(Quote).options(selectinload(Quote.created_by))
    count_query = select(func.count(Quote.id))

    if status:
        query = query.where(Quote.status == status)
        count_query = count_query.where(Quote.status == status)
    if search:
        pattern = f"%{search}%"
        search_filter = Quote.title.ilike(pattern) | Quote.customer_name.ilike(pattern) | Quote.quote_number.ilike(pattern)
        query = query.where(search_filter)
        count_query = count_query.where(search_filter)

    total = (await db.execute(count_query)).scalar() or 0

    query = query.order_by(Quote.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    quotes = result.scalars().all()

    # Get item counts
    item_counts = {}
    if quotes:
        ic_result = await db.execute(
            select(QuoteLineItem.quote_id, func.count(QuoteLineItem.id))
            .where(QuoteLineItem.quote_id.in_([q.id for q in quotes]))
            .group_by(QuoteLineItem.quote_id)
        )
        item_counts = dict(ic_result.all())

    return QuoteListResponse(
        items=[_quote_to_response(q, item_counts.get(q.id, 0)) for q in quotes],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{quote_id}", response_model=QuoteDetailResponse)
async def get_quote(
    quote_id: str,
    current_user: User = Depends(require_quotes_access),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Quote)
        .options(selectinload(Quote.line_items), selectinload(Quote.created_by))
        .where(Quote.id == quote_id)
    )
    quote = result.scalar_one_or_none()
    if not quote:
        raise HTTPException(status_code=404, detail="Quote not found")

    base = _quote_to_response(quote, len(quote.line_items))
    items = [LineItemResponse.model_validate(item) for item in quote.line_items]
    return QuoteDetailResponse(**base.model_dump(), line_items=items)


@router.put("/{quote_id}", response_model=QuoteDetailResponse)
async def update_quote(
    quote_id: str,
    data: QuoteUpdate,
    current_user: User = Depends(require_quotes_access),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Quote).options(selectinload(Quote.line_items), selectinload(Quote.created_by))
        .where(Quote.id == quote_id)
    )
    quote = result.scalar_one_or_none()
    if not quote:
        raise HTTPException(status_code=404, detail="Quote not found")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(quote, key, value)

    if "discount_percent" in update_data or "tax_percent" in update_data:
        quote.recalculate_totals()

    await db.commit()
    await db.refresh(quote)

    base = _quote_to_response(quote, len(quote.line_items))
    items = [LineItemResponse.model_validate(item) for item in quote.line_items]
    return QuoteDetailResponse(**base.model_dump(), line_items=items)


@router.delete("/{quote_id}")
async def delete_quote(
    quote_id: str,
    current_user: User = Depends(require_quotes_access),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Quote).where(Quote.id == quote_id))
    quote = result.scalar_one_or_none()
    if not quote:
        raise HTTPException(status_code=404, detail="Quote not found")
    if quote.status != QuoteStatus.DRAFT:
        raise HTTPException(status_code=400, detail="Only draft quotes can be deleted")

    await db.delete(quote)
    await db.commit()
    return {"detail": "Quote deleted"}


@router.post("/{quote_id}/line-items", response_model=LineItemResponse)
async def add_line_item(
    quote_id: str,
    data: LineItemCreate,
    current_user: User = Depends(require_quotes_access),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Quote).options(selectinload(Quote.line_items))
        .where(Quote.id == quote_id)
    )
    quote = result.scalar_one_or_none()
    if not quote:
        raise HTTPException(status_code=404, detail="Quote not found")

    item = QuoteLineItem(
        quote_id=quote.id,
        product_name=data.product_name,
        product_reference=data.product_reference,
        description=data.description,
        dimensions=data.dimensions,
        material=data.material,
        quantity=data.quantity,
        unit_price=data.unit_price,
        total_price=data.quantity * data.unit_price,
        sort_order=data.sort_order,
    )
    db.add(item)
    quote.line_items.append(item)
    quote.recalculate_totals()
    await db.commit()
    await db.refresh(item)
    return LineItemResponse.model_validate(item)


@router.put("/{quote_id}/line-items/{item_id}", response_model=LineItemResponse)
async def update_line_item(
    quote_id: str,
    item_id: str,
    data: LineItemUpdate,
    current_user: User = Depends(require_quotes_access),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(QuoteLineItem).where(QuoteLineItem.id == item_id, QuoteLineItem.quote_id == quote_id)
    )
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Line item not found")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(item, key, value)

    item.total_price = item.quantity * item.unit_price

    # Recalculate quote totals
    q_result = await db.execute(
        select(Quote).options(selectinload(Quote.line_items)).where(Quote.id == quote_id)
    )
    quote = q_result.scalar_one()
    quote.recalculate_totals()

    await db.commit()
    await db.refresh(item)
    return LineItemResponse.model_validate(item)


@router.delete("/{quote_id}/line-items/{item_id}")
async def remove_line_item(
    quote_id: str,
    item_id: str,
    current_user: User = Depends(require_quotes_access),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(QuoteLineItem).where(QuoteLineItem.id == item_id, QuoteLineItem.quote_id == quote_id)
    )
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Line item not found")

    await db.delete(item)

    q_result = await db.execute(
        select(Quote).options(selectinload(Quote.line_items)).where(Quote.id == quote_id)
    )
    quote = q_result.scalar_one()
    quote.recalculate_totals()

    await db.commit()
    return {"detail": "Line item removed"}


@router.post("/{quote_id}/send", response_model=QuoteResponse)
async def send_quote(
    quote_id: str,
    current_user: User = Depends(require_quotes_access),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Quote).where(Quote.id == quote_id))
    quote = result.scalar_one_or_none()
    if not quote:
        raise HTTPException(status_code=404, detail="Quote not found")
    if quote.status != QuoteStatus.DRAFT:
        raise HTTPException(status_code=400, detail="Only draft quotes can be sent")

    quote.status = QuoteStatus.SENT
    await db.commit()
    await db.refresh(quote)
    return _quote_to_response(quote)


@router.post("/{quote_id}/duplicate", response_model=QuoteDetailResponse)
async def duplicate_quote(
    quote_id: str,
    current_user: User = Depends(require_quotes_access),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Quote).options(selectinload(Quote.line_items), selectinload(Quote.created_by))
        .where(Quote.id == quote_id)
    )
    original = result.scalar_one_or_none()
    if not original:
        raise HTTPException(status_code=404, detail="Quote not found")

    new_quote = Quote(
        quote_number=_generate_quote_number(),
        title=f"Copy of {original.title}",
        customer_name=original.customer_name,
        customer_email=original.customer_email,
        customer_phone=original.customer_phone,
        customer_address=original.customer_address,
        discount_percent=original.discount_percent,
        tax_percent=original.tax_percent,
        notes=original.notes,
        valid_until=original.valid_until,
        created_by_id=current_user.id,
    )
    db.add(new_quote)
    await db.flush()

    for item in original.line_items:
        new_item = QuoteLineItem(
            quote_id=new_quote.id,
            product_name=item.product_name,
            product_reference=item.product_reference,
            description=item.description,
            dimensions=item.dimensions,
            material=item.material,
            quantity=item.quantity,
            unit_price=item.unit_price,
            total_price=item.total_price,
            sort_order=item.sort_order,
        )
        db.add(new_item)
        new_quote.line_items.append(new_item)

    new_quote.recalculate_totals()
    await db.commit()
    await db.refresh(new_quote)

    # Reload
    result = await db.execute(
        select(Quote).options(selectinload(Quote.line_items), selectinload(Quote.created_by))
        .where(Quote.id == new_quote.id)
    )
    new_quote = result.scalar_one()

    base = _quote_to_response(new_quote, len(new_quote.line_items))
    items = [LineItemResponse.model_validate(i) for i in new_quote.line_items]
    return QuoteDetailResponse(**base.model_dump(), line_items=items)


@router.post("/ai-build", response_model=QuoteDetailResponse)
async def ai_build_quote(
    data: AIBuildRequest,
    current_user: User = Depends(require_quotes_access),
    db: AsyncSession = Depends(get_db),
):
    """AI-assisted quote building from natural language description."""
    from app.services.llm.llm_service import llm_service
    from app.services.rag.knowledge_service import knowledge_service
    import json

    # First retrieve relevant products from RAG
    rag_result = await knowledge_service.query(
        query_text=data.description,
        brain="product",
        db=db,
    )

    # Use LLM to extract line items from the description + product context
    system_prompt = (
        "You are Magari AiGENT. Given a customer's furniture requirements and product catalog context, "
        "suggest a Bill of Quantities (BOQ) as a JSON object.\n\n"
        "Return JSON: {\"title\": \"...\", \"line_items\": [{\"product_name\": \"...\", "
        "\"description\": \"...\", \"dimensions\": \"...\", \"material\": \"...\", "
        "\"quantity\": 1, \"unit_price\": 0}]}\n\n"
        "Use real product names from the context when possible. Set unit_price to 0 if unknown."
    )
    user_prompt = (
        f"Product catalog context:\n{rag_result.answer}\n\n"
        f"Customer request: {data.description}\n"
    )
    if data.budget_hint:
        user_prompt += f"Budget hint: {data.budget_hint}\n"

    try:
        result = await llm_service.client.chat(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.3,
            format="json",
        )
        content = result.get("message", {}).get("content", "{}")
        parsed = json.loads(content)
    except Exception:
        parsed = {"title": "Quote", "line_items": []}

    # Create the quote
    quote = Quote(
        quote_number=_generate_quote_number(),
        title=parsed.get("title", f"AI Quote: {data.description[:50]}"),
        customer_name=data.customer_name or "TBD",
        created_by_id=current_user.id,
    )
    db.add(quote)
    await db.flush()

    for i, item_data in enumerate(parsed.get("line_items", [])):
        qty = max(1, int(item_data.get("quantity", 1)))
        price = max(0, float(item_data.get("unit_price", 0)))
        item = QuoteLineItem(
            quote_id=quote.id,
            product_name=item_data.get("product_name", "Product"),
            description=item_data.get("description"),
            dimensions=item_data.get("dimensions"),
            material=item_data.get("material"),
            quantity=qty,
            unit_price=price,
            total_price=qty * price,
            sort_order=i,
        )
        db.add(item)
        quote.line_items.append(item)

    quote.recalculate_totals()
    await db.commit()
    await db.refresh(quote)

    result = await db.execute(
        select(Quote).options(selectinload(Quote.line_items), selectinload(Quote.created_by))
        .where(Quote.id == quote.id)
    )
    quote = result.scalar_one()

    base = _quote_to_response(quote, len(quote.line_items))
    items = [LineItemResponse.model_validate(i) for i in quote.line_items]
    return QuoteDetailResponse(**base.model_dump(), line_items=items)
