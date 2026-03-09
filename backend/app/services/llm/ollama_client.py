"""
Magari AiGENT Ollama Client

Async HTTP client wrapping Ollama API for local LLM inference.
"""

import time
from typing import Optional, List, Dict, Any

import httpx
import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)


class OllamaClient:
    """Async HTTP client for Ollama API."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        embed_model: Optional[str] = None,
        timeout: float = 120.0,
    ):
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self.model = model or settings.OLLAMA_MODEL
        self.embed_model = embed_model or settings.OLLAMA_EMBED_MODEL
        self.timeout = timeout

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.base_url,
            timeout=httpx.Timeout(self.timeout),
        )

    async def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        format: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate a completion from Ollama."""
        payload: Dict[str, Any] = {
            "model": model or self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
            },
        }
        if system:
            payload["system"] = system
        if max_tokens:
            payload["options"]["num_predict"] = max_tokens
        if format:
            payload["format"] = format

        start = time.time()
        async with self._client() as client:
            resp = await client.post("/api/generate", json=payload)
            resp.raise_for_status()
            result = resp.json()

        elapsed_ms = int((time.time() - start) * 1000)
        logger.debug("ollama_generate", model=payload["model"], elapsed_ms=elapsed_ms)
        return result

    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        format: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Chat completion from Ollama."""
        payload: Dict[str, Any] = {
            "model": model or self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
            },
        }
        if max_tokens:
            payload["options"]["num_predict"] = max_tokens
        if format:
            payload["format"] = format

        start = time.time()
        async with self._client() as client:
            resp = await client.post("/api/chat", json=payload)
            resp.raise_for_status()
            result = resp.json()

        elapsed_ms = int((time.time() - start) * 1000)
        logger.debug("ollama_chat", model=payload["model"], elapsed_ms=elapsed_ms)
        return result

    async def embed(self, text: str, model: Optional[str] = None) -> List[float]:
        """Generate embedding for a single text."""
        payload = {
            "model": model or self.embed_model,
            "input": text,
        }

        async with self._client() as client:
            resp = await client.post("/api/embed", json=payload)
            resp.raise_for_status()
            result = resp.json()

        embeddings = result.get("embeddings", [])
        if embeddings:
            return embeddings[0]
        return []

    async def embed_batch(self, texts: List[str], model: Optional[str] = None) -> List[List[float]]:
        """Generate embeddings for a batch of texts."""
        payload = {
            "model": model or self.embed_model,
            "input": texts,
        }

        async with self._client() as client:
            resp = await client.post("/api/embed", json=payload)
            resp.raise_for_status()
            result = resp.json()

        return result.get("embeddings", [])

    async def health_check(self) -> bool:
        """Check if Ollama is reachable."""
        try:
            async with self._client() as client:
                resp = await client.get("/api/tags")
                return resp.status_code == 200
        except Exception:
            return False

    async def list_models(self) -> List[Dict[str, Any]]:
        """List available models."""
        async with self._client() as client:
            resp = await client.get("/api/tags")
            resp.raise_for_status()
            result = resp.json()
        return result.get("models", [])


# Singleton instance
ollama_client = OllamaClient()
