"""
Magari AiGENT Chat Endpoints
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.user import User
from app.models.conversation import Conversation, Message, ConversationStatus, ConversationContext, MessageDirection, MessageType
from app.models.document_chunk import DocumentChunk
from app.api.v1.deps import get_current_active_user
from app.core.security import verify_token
from app.schemas.chat import ChatRequest, ChatResponse, ConversationResponse, Citation

router = APIRouter()

optional_security = HTTPBearer(auto_error=False)


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(optional_security),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """Get user from token if provided, otherwise return None."""
    if not credentials:
        return None
    payload = verify_token(credentials.credentials, token_type="access")
    if not payload:
        return None
    user_id = payload.get("sub")
    if not user_id:
        return None
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


@router.post("/send", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    """Send a message and get AI response with citations. Works with or without authentication."""
    from app.services.agent.graph_agent import run_agent

    # Get or create conversation
    conversation = None
    if request.conversation_id:
        query = select(Conversation).where(Conversation.id == request.conversation_id)
        if user:
            query = query.where(Conversation.user_id == user.id)
        result = await db.execute(query)
        conversation = result.scalar_one_or_none()

    if not conversation:
        conversation = Conversation(
            user_id=user.id if user else None,
            platform="web",
            status=ConversationStatus.ACTIVE,
            current_context=ConversationContext.GENERAL,
        )
        db.add(conversation)
        await db.flush()

    # Save user message
    user_message = Message(
        conversation_id=conversation.id,
        direction=MessageDirection.INBOUND,
        message_type=MessageType.TEXT,
        content=request.message,
    )
    db.add(user_message)

    # Build conversation history
    history_result = await db.execute(
        select(Message).where(
            Message.conversation_id == conversation.id
        ).order_by(Message.created_at.desc()).limit(10)
    )
    history_messages = list(reversed(history_result.scalars().all()))
    conversation_history = [
        {
            "role": "user" if m.direction == MessageDirection.INBOUND else "assistant",
            "content": m.content or "",
        }
        for m in history_messages if m.content
    ]

    # Run agent
    user_role = user.role.value if user else "guest"
    user_brains = user.access_brains if user else None

    # Check if brain is an API source (format: "api:<slug>")
    target_brain = request.brain
    api_source_id = None
    if target_brain and target_brain.startswith("api:"):
        from app.models.api_source import ApiSource
        api_slug = target_brain[4:]  # strip "api:" prefix
        api_result = await db.execute(
            select(ApiSource).where(ApiSource.slug == api_slug, ApiSource.is_active == True)
        )
        api_source = api_result.scalar_one_or_none()
        if api_source:
            api_source_id = str(api_source.id)
        else:
            # API source not found — fall back to auto
            target_brain = None

    agent_state = await run_agent(
        message=request.message,
        conversation_history=conversation_history,
        user_role=user_role,
        user_brains=user_brains,
        target_brain=target_brain,
        api_source_id=api_source_id,
    )

    # Build citations with image URLs
    citations = []
    if request.include_citations and agent_state.get("citations"):
        # Look up image_paths for cited chunks
        chunk_image_map = {}
        try:
            chunk_ids = [
                c["chunk_id"] for c in agent_state["citations"]
                if c.get("chunk_id")
            ]
            if chunk_ids:
                img_result = await db.execute(
                    select(DocumentChunk.id, DocumentChunk.image_paths)
                    .where(DocumentChunk.id.in_(chunk_ids))
                )
                for row in img_result.all():
                    paths = row[1]
                    if paths:
                        chunk_image_map[str(row[0])] = [
                            f"/static/documents/{p}" for p in paths
                        ]
        except Exception:
            pass  # Image lookup is best-effort

        for c in agent_state["citations"]:
            try:
                chunk_id = c["chunk_id"]
                image_urls = c.get("image_urls") or chunk_image_map.get(chunk_id)
                citations.append(Citation(
                    document_id=c["document_id"],
                    document_title=c.get("document_title", ""),
                    chunk_id=chunk_id,
                    content_snippet=c.get("content_snippet", ""),
                    page_number=c.get("page_number"),
                    section_title=c.get("section_title"),
                    relevance_score=c.get("relevance_score", 0.0),
                    image_urls=image_urls,
                ))
            except Exception:
                continue

    # Save assistant message
    assistant_message = Message(
        conversation_id=conversation.id,
        direction=MessageDirection.OUTBOUND,
        message_type=MessageType.TEXT,
        content=agent_state.get("response", ""),
        citations={"citations": [c.model_dump(mode="json") for c in citations]} if citations else None,
        brain_used=agent_state.get("target_brain"),
        confidence=agent_state.get("confidence"),
        intent_detected=agent_state.get("intent"),
    )
    db.add(assistant_message)

    # Update conversation
    conversation.turn_count += 1
    conversation.last_message_at = datetime.now(timezone.utc)

    await db.commit()

    # Lead capture hook (best-effort, non-blocking)
    try:
        import asyncio
        from app.api.v1.endpoints.leads import maybe_capture_lead
        from app.db.session import AsyncSessionLocal
        async def _capture():
            async with AsyncSessionLocal() as lead_db:
                await maybe_capture_lead(
                    message=request.message,
                    response=agent_state.get("response", ""),
                    conversation_id=str(conversation.id),
                    db=lead_db,
                )
        asyncio.create_task(_capture())
    except Exception:
        pass  # Lead capture is best-effort

    return ChatResponse(
        content=agent_state.get("response", ""),
        conversation_id=conversation.id,
        message_id=assistant_message.id,
        citations=citations,
        brain_used=agent_state.get("target_brain"),
        confidence=agent_state.get("confidence"),
        processing_time_ms=agent_state.get("processing_time_ms"),
        model_used=agent_state.get("model_used", "llama3.1:8b"),
        follow_up_questions=agent_state.get("follow_up_questions", []),
    )


@router.get("/conversation/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a conversation with messages."""
    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id,
        )
    )
    conversation = result.scalar_one_or_none()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    messages = [
        {
            "id": str(m.id),
            "direction": m.direction.value,
            "content": m.content,
            "citations": m.citations,
            "brain_used": m.brain_used,
            "confidence": m.confidence,
            "created_at": m.created_at.isoformat(),
        }
        for m in conversation.messages
    ]

    return ConversationResponse(
        id=conversation.id,
        status=conversation.status.value,
        current_context=conversation.current_context.value,
        turn_count=conversation.turn_count,
        created_at=conversation.created_at,
        messages=messages,
    )
