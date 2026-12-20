"""Tavily web search used for hotel research."""

import httpx
from langchain_core.tools import tool

from app.config import Settings, get_settings
from app.errors import ConfigurationError, ExternalServiceError

TAVILY_URL = "https://api.tavily.com/search"


def search_hotel_web(
    query: str,
    max_results: int = 6,
    settings: Settings | None = None,
    client: httpx.Client | None = None,
) -> list[dict]:
    settings = settings or get_settings()
    if not settings.tavily_configured:
        raise ConfigurationError("TAVILY_API_KEY is not set.")

    owns_client = client is None
    client = client or httpx.Client(timeout=settings.http_timeout_seconds)
    try:
        try:
            response = client.post(
                TAVILY_URL,
                headers={"Authorization": f"Bearer {settings.tavily_api_key}"},
                json={
                    "query": query,
                    "search_depth": "basic",
                    "max_results": max_results,
                    "include_answer": False,
                },
            )
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPStatusError as exc:
            raise ExternalServiceError(
                f"Tavily returned HTTP {exc.response.status_code}."
            ) from None
        except httpx.HTTPError as exc:
            raise ExternalServiceError(f"Tavily request failed ({type(exc).__name__}).") from None
        except ValueError:
            raise ExternalServiceError("Tavily returned invalid JSON.") from None
    finally:
        if owns_client:
            client.close()

    results = payload.get("results") if isinstance(payload, dict) else None
    cleaned = []
    for item in results or []:
        if not isinstance(item, dict) or not item.get("title"):
            continue
        cleaned.append(
            {
                "title": str(item.get("title"))[:200],
                "url": item.get("url"),
                "content": str(item.get("content") or "")[:800],
            }
        )
    return cleaned[:max_results]


@tool("search_hotels")
def search_hotels(query: str, max_results: int = 6) -> list[dict]:
    """Search the web (Tavily) for hotels matching the query."""
    return search_hotel_web(query, max_results)
