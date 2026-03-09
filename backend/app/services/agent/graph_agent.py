"""
Magari AiGENT Multi-Agent System

LangGraph-based router that classifies intent and routes to appropriate handler:
- RAG: Knowledge base queries
- API: Internal system queries (order status, inventory)
- Reasoning: Multi-brain synthesis
- Direct: Greetings, small talk, out-of-scope
"""

import time
from typing import Any, Dict, List, Optional, TypedDict

import structlog
from langgraph.graph import StateGraph, END

from app.core.config import settings

logger = structlog.get_logger(__name__)


class MagariAgentState(TypedDict, total=False):
    """State passed through the agent graph."""
    message: str
    conversation_history: Optional[List[Dict[str, str]]]
    user_role: Optional[str]
    user_brains: Optional[List[str]]
    intent: Optional[str]
    target_brain: Optional[str]
    api_source_id: Optional[str]
    routed_to: Optional[str]
    rag_response: Optional[Dict[str, Any]]
    api_response: Optional[Dict[str, Any]]
    response: Optional[str]
    citations: Optional[List[Dict[str, Any]]]
    confidence: Optional[float]
    processing_time_ms: Optional[int]
    model_used: Optional[str]


async def router_node(state: MagariAgentState) -> MagariAgentState:
    """Classify intent and determine routing."""
    from app.services.llm.llm_service import llm_service

    message = state.get("message", "")
    history = state.get("conversation_history")

    # Use pre-set brain from caller if available
    preset_brain = state.get("target_brain")

    # If an API source is explicitly selected, route directly to api node
    if state.get("api_source_id"):
        logger.info("agent_routed", intent="api_query", routed_to="api", target_brain=preset_brain)
        return {
            "intent": "api_query",
            "target_brain": preset_brain,
            "routed_to": "api",
            "confidence": 1.0,
        }

    try:
        classification = await llm_service.classify_intent(message, history)
        intent = classification.get("intent", "knowledge_query")
        target_brain = preset_brain or classification.get("target_brain")
        confidence = classification.get("confidence", 0.5)
    except Exception as e:
        logger.warning("intent_classification_failed", error=str(e))
        intent = "knowledge_query"
        target_brain = preset_brain
        confidence = 0.5

    # Determine routing
    if intent in ("greeting", "small_talk", "out_of_scope"):
        routed_to = "direct"
    elif intent == "order_status":
        routed_to = "api"
    elif intent in ("knowledge_query", "product_inquiry", "sop_lookup", "training_query", "design_consultation"):
        routed_to = "rag"
    else:
        routed_to = "rag"

    logger.info("agent_routed", intent=intent, routed_to=routed_to, target_brain=target_brain)

    return {
        "intent": intent,
        "target_brain": target_brain,
        "routed_to": routed_to,
        "confidence": confidence,
    }


async def rag_node(state: MagariAgentState) -> MagariAgentState:
    """Handle knowledge queries via RAG pipeline."""
    from app.services.rag.knowledge_service import knowledge_service
    from app.db.session import AsyncSessionLocal

    message = state.get("message", "")
    target_brain = state.get("target_brain")

    start = time.time()
    try:
        async with AsyncSessionLocal() as db:
            result = await knowledge_service.query(
                query_text=message,
                brain=target_brain,
                db=db,
            )
        elapsed = int((time.time() - start) * 1000)

        citations = [
            {
                "document_id": str(c.document_id),
                "document_title": c.document_title,
                "chunk_id": str(c.chunk_id),
                "content_snippet": c.content_snippet,
                "page_number": c.page_number,
                "section_title": c.section_title,
                "relevance_score": c.relevance_score,
                "image_urls": c.image_urls,
            }
            for c in result.citations
        ]

        return {
            "response": result.answer,
            "citations": citations,
            "confidence": result.confidence,
            "processing_time_ms": elapsed,
            "model_used": result.model,
            "target_brain": result.brain_used or target_brain,
        }
    except Exception as e:
        logger.error("rag_query_failed", error=str(e))
        return {
            "response": "I'm sorry, I couldn't find relevant information in the knowledge base. Please try rephrasing your question.",
            "citations": [],
            "confidence": 0.0,
            "processing_time_ms": int((time.time() - start) * 1000),
        }


async def api_node(state: MagariAgentState) -> MagariAgentState:
    """Handle queries via registered external REST APIs."""
    from app.services.agent.api_service import call_api
    from app.services.llm.llm_service import llm_service
    from app.models.api_source import ApiSource
    from app.db.session import AsyncSessionLocal
    from sqlalchemy import select

    message = state.get("message", "")
    api_source_id = state.get("api_source_id")

    start = time.time()

    if not api_source_id:
        return {
            "response": (
                "I can help with external data queries, but no API source was selected. "
                "Please choose an API source from the brain selector, or try asking about "
                "our products and knowledge base instead."
            ),
            "citations": [],
            "confidence": 0.5,
            "processing_time_ms": 0,
        }

    try:
        # Load API source from DB
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(ApiSource).where(ApiSource.id == api_source_id)
            )
            api_source = result.scalar_one_or_none()

        if not api_source:
            return {
                "response": "The selected API source could not be found. It may have been removed.",
                "citations": [],
                "confidence": 0.0,
                "processing_time_ms": int((time.time() - start) * 1000),
            }

        # Call the external API
        api_result = await call_api(api_source, message)

        if not api_result.success:
            error_detail = api_result.error or "Unknown error"
            return {
                "response": (
                    f"I tried to fetch data from **{api_source.name}** but encountered an error: "
                    f"{error_detail}. Please check the API configuration or try again later."
                ),
                "citations": [],
                "confidence": 0.3,
                "processing_time_ms": int((time.time() - start) * 1000),
            }

        # Use LLM to summarize the API response for the user
        import json
        api_data_str = json.dumps(api_result.response_data, indent=2, default=str)
        # Truncate very large responses
        if len(api_data_str) > 8000:
            api_data_str = api_data_str[:8000] + "\n... (truncated)"

        system_prompt = (
            f"You are Magari AiGENT. The user asked a question and we fetched data from "
            f"the external API '{api_source.name}' ({api_source.description or 'no description'}). "
            f"Summarize the API response to answer the user's question clearly and concisely. "
            f"If the data doesn't answer their question, say so."
        )
        user_prompt = (
            f"API Response:\n```json\n{api_data_str}\n```\n\n"
            f"User's question: {message}\n\n"
            f"Provide a clear, helpful answer based on the API data above."
        )

        llm_result = await llm_service.client.chat(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.3,
        )

        answer = llm_result.get("message", {}).get("content", "I received data but couldn't summarize it.")
        elapsed = int((time.time() - start) * 1000)

        return {
            "response": answer,
            "citations": [],
            "confidence": 0.85,
            "processing_time_ms": elapsed,
            "model_used": llm_result.get("model", "llama3.1:8b"),
            "target_brain": state.get("target_brain"),
        }

    except Exception as e:
        logger.error("api_node_failed", error=str(e), api_source_id=api_source_id)
        return {
            "response": "I'm sorry, something went wrong while fetching data from the external API. Please try again.",
            "citations": [],
            "confidence": 0.0,
            "processing_time_ms": int((time.time() - start) * 1000),
        }


async def reasoning_node(state: MagariAgentState) -> MagariAgentState:
    """Multi-brain synthesis - query multiple brains and synthesize."""
    from app.services.rag.knowledge_service import knowledge_service
    from app.services.llm.llm_service import llm_service
    from app.db.session import AsyncSessionLocal

    message = state.get("message", "")
    user_brains = state.get("user_brains", settings.ENABLED_BRAINS)

    start = time.time()
    all_chunks = []
    all_citations = []

    # Query top 2 most relevant brains
    async with AsyncSessionLocal() as db:
        for brain in (user_brains or settings.ENABLED_BRAINS)[:2]:
            try:
                result = await knowledge_service.query(
                    query_text=message,
                    brain=brain,
                    db=db,
                )
                for c in result.citations:
                    all_citations.append({
                        "document_id": str(c.document_id),
                        "document_title": c.document_title,
                        "chunk_id": str(c.chunk_id),
                        "content_snippet": c.content_snippet,
                        "page_number": c.page_number,
                        "section_title": c.section_title,
                        "relevance_score": c.relevance_score,
                        "image_urls": c.image_urls,
                    })
            except Exception:
                continue

    elapsed = int((time.time() - start) * 1000)

    # Use the last result's answer if available
    response = result.answer if 'result' in dir() else "I couldn't synthesize information from multiple sources."

    return {
        "response": response,
        "citations": all_citations,
        "confidence": 0.7,
        "processing_time_ms": elapsed,
    }


async def direct_node(state: MagariAgentState) -> MagariAgentState:
    """Handle greetings, small talk, and out-of-scope messages."""
    from app.services.llm.llm_service import llm_service

    message = state.get("message", "").lower()
    intent = state.get("intent", "")

    if intent == "greeting" or any(g in message for g in ["hello", "hi", "hey", "good morning", "good afternoon"]):
        response = (
            "Hello! I'm Magari AiGENT, your knowledge assistant for Magari's premium furniture collections. "
            "I can help you with:\n\n"
            "- **Product information** — Collections, dimensions, pricing\n"
            "- **Materials & care** — Fabrics, woods, leather care guides\n"
            "- **Design guidance** — Space planning, style matching\n"
            "- **Ergonomics** — Comfort features, specifications\n"
            "- **SOPs** — Standard operating procedures\n"
            "- **Training** — Product training materials\n\n"
            "What would you like to know?"
        )
    elif intent == "out_of_scope":
        response = (
            "I'm specialized in Magari furniture knowledge. I can help with product details, "
            "materials, design guidelines, ergonomics, and operating procedures. "
            "Could you rephrase your question to relate to one of these areas?"
        )
    else:
        # Small talk - brief and redirect
        response = (
            "Thanks for chatting! I'm here to help with anything related to Magari's "
            "furniture collections and knowledge base. What can I help you with?"
        )

    return {
        "response": response,
        "citations": [],
        "confidence": 1.0,
        "processing_time_ms": 0,
    }


def route_decision(state: MagariAgentState) -> str:
    """Conditional edge: decide which node to route to."""
    routed_to = state.get("routed_to", "rag")
    if routed_to == "direct":
        return "direct"
    elif routed_to == "api":
        return "api"
    elif routed_to == "reasoning":
        return "reasoning"
    else:
        return "rag"


def build_graph():
    """Build the LangGraph agent graph."""
    graph = StateGraph(MagariAgentState)

    # Add nodes
    graph.add_node("router", router_node)
    graph.add_node("rag", rag_node)
    graph.add_node("api", api_node)
    graph.add_node("reasoning", reasoning_node)
    graph.add_node("direct", direct_node)

    # Set entry point
    graph.set_entry_point("router")

    # Conditional routing from router
    graph.add_conditional_edges(
        "router",
        route_decision,
        {
            "rag": "rag",
            "api": "api",
            "reasoning": "reasoning",
            "direct": "direct",
        },
    )

    # All handler nodes go to END
    graph.add_edge("rag", END)
    graph.add_edge("api", END)
    graph.add_edge("reasoning", END)
    graph.add_edge("direct", END)

    return graph.compile()


GRAPH = build_graph()


async def run_agent(
    message: str,
    conversation_history: Optional[List[Dict[str, str]]] = None,
    user_role: Optional[str] = None,
    user_brains: Optional[List[str]] = None,
    target_brain: Optional[str] = None,
    api_source_id: Optional[str] = None,
) -> MagariAgentState:
    """Run the multi-agent graph."""
    state: MagariAgentState = {
        "message": message,
        "conversation_history": conversation_history,
        "user_role": user_role,
        "user_brains": user_brains,
    }
    # If caller specifies a brain, pre-set it so the router can use it
    if target_brain:
        state["target_brain"] = target_brain
    # If an API source is selected, pass its ID for the api_node
    if api_source_id:
        state["api_source_id"] = api_source_id
    return await GRAPH.ainvoke(state)
