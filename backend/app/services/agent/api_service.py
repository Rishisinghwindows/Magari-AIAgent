"""
Magari AiGENT External API Service

HTTP client for calling registered external REST APIs.
"""

import json
import time
from typing import Any, Optional

import httpx
import structlog

from app.models.api_source import ApiSource, HttpMethod
from app.schemas.api_source import ApiSourceTestResponse

logger = structlog.get_logger(__name__)


def _build_url(api_source: ApiSource, user_query: str) -> str:
    """Build the final URL by substituting {query} in base_url or query_template."""
    base = api_source.base_url.rstrip("/")
    template = api_source.query_template

    if template:
        # query_template could be a path like "/orders/{query}" or full override
        rendered = template.replace("{query}", user_query)
        if rendered.startswith("http"):
            return rendered
        return f"{base}{rendered}"

    # No template — append query as a path segment for GET, or just use base_url for POST
    if api_source.method == HttpMethod.GET:
        return f"{base}/{user_query}"
    return base


def _build_body(api_source: ApiSource, user_query: str) -> Optional[dict]:
    """Build POST body if applicable."""
    if api_source.method != HttpMethod.POST:
        return None

    template = api_source.query_template
    if template:
        # Try to parse template as JSON with {query} placeholder
        try:
            rendered = template.replace("{query}", user_query)
            return json.loads(rendered)
        except json.JSONDecodeError:
            pass

    # Default body
    return {"query": user_query}


async def call_api(api_source: ApiSource, user_query: str) -> ApiSourceTestResponse:
    """
    Call an external API and return the result.

    Returns an ApiSourceTestResponse with success/error info.
    """
    url = _build_url(api_source, user_query)
    body = _build_body(api_source, user_query)
    headers = dict(api_source.headers) if api_source.headers else {}

    start = time.time()

    try:
        async with httpx.AsyncClient(timeout=api_source.timeout_seconds) as client:
            if api_source.method == HttpMethod.GET:
                resp = await client.get(url, headers=headers)
            else:
                if "Content-Type" not in headers and "content-type" not in headers:
                    headers["Content-Type"] = "application/json"
                resp = await client.post(url, headers=headers, json=body)

        elapsed_ms = int((time.time() - start) * 1000)

        # Try to parse JSON response
        try:
            data = resp.json()
        except Exception:
            data = resp.text

        if resp.is_success:
            return ApiSourceTestResponse(
                success=True,
                status_code=resp.status_code,
                response_data=data,
                elapsed_ms=elapsed_ms,
            )
        else:
            return ApiSourceTestResponse(
                success=False,
                status_code=resp.status_code,
                response_data=data,
                error=f"HTTP {resp.status_code}",
                elapsed_ms=elapsed_ms,
            )

    except httpx.TimeoutException:
        elapsed_ms = int((time.time() - start) * 1000)
        logger.warning("api_call_timeout", url=url, timeout=api_source.timeout_seconds)
        return ApiSourceTestResponse(
            success=False,
            error=f"Request timed out after {api_source.timeout_seconds}s",
            elapsed_ms=elapsed_ms,
        )
    except Exception as e:
        elapsed_ms = int((time.time() - start) * 1000)
        logger.error("api_call_failed", url=url, error=str(e))
        return ApiSourceTestResponse(
            success=False,
            error=str(e),
            elapsed_ms=elapsed_ms,
        )
