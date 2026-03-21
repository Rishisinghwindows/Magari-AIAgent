"""
Magari AiGENT LLM Service

Application-level facade for LLM operations.
"""

import json
from typing import Optional, List, Dict, Any

import structlog

from app.core.config import settings
from .ollama_client import ollama_client

logger = structlog.get_logger(__name__)


class LLMService:
    """High-level LLM operations for the application."""

    def __init__(self):
        self.client = ollama_client

    async def classify_intent(self, message: str, conversation_history: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """Classify user intent for routing."""
        system_prompt = (
            "You are a message classifier for Magari, a premium furniture company. "
            "Classify the user's message intent. Return JSON only.\n\n"
            "IMPORTANT RULES:\n"
            "- If the user asks about ANY specific name, term, product, collection, material, or furniture item, "
            "classify as 'product_inquiry' with target_brain 'product'. NEVER classify these as greeting or small_talk.\n"
            "- 'What is X', 'Tell me about X', 'Do you have X' are ALWAYS product_inquiry or knowledge_query.\n"
            "- Only classify as 'greeting' for pure greetings like 'hi', 'hello', 'good morning' with no other question.\n"
            "- When in doubt, default to 'knowledge_query'.\n\n"
            'Return format: {"intent": "<one of: knowledge_query, product_inquiry, order_status, design_consultation, sop_lookup, training_query, support_query, quote_request, analytics_query, greeting, small_talk, out_of_scope>", '
            '"target_brain": "<one of: product, materials, ergonomics, design, sops, training, null>", '
            '"confidence": <0.0-1.0>}\n\n'
            "Additional intents:\n"
            "- 'support_query': warranty claims, installation issues, repair requests, complaints, care guidance\n"
            "- 'quote_request': pricing requests, BOQ, quote generation, cost estimates, bulk orders\n"
            "- 'analytics_query': data questions like 'how many tickets', 'show me lead stats', 'average response time'"
        )

        messages = [{"role": "system", "content": system_prompt}]
        if conversation_history:
            messages.extend(conversation_history[-4:])
        messages.append({"role": "user", "content": message})

        try:
            result = await self.client.chat(
                messages=messages,
                temperature=0.1,
                format="json",
            )
            content = result.get("message", {}).get("content", "{}")
            return json.loads(content)
        except Exception as e:
            logger.warning("intent_classification_failed", error=str(e))
            return {"intent": "knowledge_query", "target_brain": None, "confidence": 0.5}

    async def generate_answer(
        self,
        query: str,
        context_chunks: List[str],
        brain: Optional[str] = None,
        conversation_history: Optional[List[Dict]] = None,
    ) -> Dict[str, Any]:
        """Generate a grounded answer using retrieved context."""
        context_text = "\n\n---\n\n".join(context_chunks) if context_chunks else "No relevant context found."

        system_prompt = (
            "You are Magari AiGENT, a knowledgeable assistant for Magari, a premium Italian-inspired furniture company. "
            "Answer questions using ONLY the provided context. "
            "If the context doesn't contain enough information, say so honestly. "
            "Always cite which context sections you used. "
            "Be concise, professional, and helpful."
        )

        user_prompt = (
            f"Context from knowledge base:\n{context_text}\n\n"
            f"Question: {query}\n\n"
            "Provide a grounded answer based on the context above. "
            "If citing information, reference the source section."
        )

        messages = [{"role": "system", "content": system_prompt}]
        if conversation_history:
            messages.extend(conversation_history[-4:])
        messages.append({"role": "user", "content": user_prompt})

        result = await self.client.chat(
            messages=messages,
            temperature=0.3,
        )

        return {
            "content": result.get("message", {}).get("content", "I couldn't generate an answer."),
            "model": result.get("model", settings.OLLAMA_MODEL),
        }

    async def extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text for BM25 indexing."""
        prompt = (
            f"Extract the 5-10 most important keywords from this text. "
            f"Return as JSON array of strings only.\n\nText: {text[:1000]}"
        )

        try:
            result = await self.client.generate(
                prompt=prompt,
                temperature=0.1,
                format="json",
            )
            content = result.get("response", "[]")
            parsed = json.loads(content)
            if isinstance(parsed, list):
                return parsed
            if isinstance(parsed, dict) and "keywords" in parsed:
                return parsed["keywords"]
            return []
        except Exception as e:
            logger.warning("keyword_extraction_failed", error=str(e))
            return []

    async def summarize_document(self, text: str) -> str:
        """Summarize a document for metadata."""
        prompt = (
            f"Summarize the following document in 2-3 sentences:\n\n{text[:3000]}"
        )

        result = await self.client.generate(
            prompt=prompt,
            temperature=0.3,
            max_tokens=200,
        )
        return result.get("response", "")

    async def generate_follow_ups(self, query: str, answer: str, product_names: List[str]) -> List[str]:
        """Generate 3 contextual follow-up questions based on the conversation."""
        products_str = ", ".join(product_names[:5]) if product_names else "the products mentioned"
        prompt = (
            f"Based on this furniture Q&A, suggest exactly 3 short follow-up questions the user might ask next.\n\n"
            f"User asked: {query}\n"
            f"Answer mentioned: {products_str}\n"
            f"Answer summary: {answer[:300]}\n\n"
            f"Rules:\n"
            f"- Questions must be specific to the products/topics discussed\n"
            f"- Keep each question under 10 words\n"
            f"- Include at least one about price/options and one about similar products\n"
            f"- Return ONLY a JSON array of 3 strings, nothing else\n"
            f"Example: [\"What fabrics are available for Gola?\", \"Show me similar armchairs\", \"Is Gola available in leather?\"]"
        )

        try:
            result = await self.client.generate(
                prompt=prompt,
                temperature=0.5,
                max_tokens=200,
            )
            content = result.get("response", "[]")
            # Extract JSON array from response
            import re
            match = re.search(r'\[.*?\]', content, re.DOTALL)
            if match:
                parsed = json.loads(match.group())
                if isinstance(parsed, list):
                    return [str(q).strip() for q in parsed[:3] if q]
            return []
        except Exception as e:
            logger.warning("follow_up_generation_failed", error=str(e))
            return []

    async def embed_text(self, text: str) -> List[float]:
        """Generate embedding for a single text."""
        return await self.client.embed(text)

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        return await self.client.embed_batch(texts)


# Singleton
llm_service = LLMService()
