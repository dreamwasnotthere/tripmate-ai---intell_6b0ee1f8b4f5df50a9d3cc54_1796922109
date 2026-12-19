"""Agent 2: hotel research (Tavily + LLM extraction)."""

import json
import logging

from app.agents.state import TripState
from app.config import get_settings
from app.errors import ConfigurationError, ExternalServiceError, LLMError
from app.llm import structured_invoke
from app.prompts import HOTEL_EXTRACT_SYSTEM
from app.schemas import HotelOption, HotelShortlist
from app.tools import search_hotels

logger = logging.getLogger(__name__)


def build_query(request: dict) -> str:
    style = request.get("travel_style") or "well-reviewed"
    interests = " ".join((request.get("interests") or [])[:2])
    return f"best {style} hotels in {request['destination_city']} price per night {interests}".strip()


def hotel_agent(state: TripState) -> dict:
    request = state["request"]
    try:
        results = search_hotels.invoke(
            {"query": build_query(request), "max_results": get_settings().max_hotel_results}
        )
    except (ExternalServiceError, ConfigurationError) as exc:
        logger.warning("hotel_agent degraded: %s", exc)
        return {"hotels": [], "warnings": [f"Hotel research unavailable: {exc}"]}

    if not results:
        return {"hotels": [], "warnings": ["No hotel results were found for this destination."]}

    human = (
        "Traveller request:\n"
        + json.dumps(request, default=str)
        + "\n\nWeb search results:\n"
        + json.dumps(results)
    )
    try:
        shortlist = structured_invoke(HotelShortlist, HOTEL_EXTRACT_SYSTEM, human)
        hotels = [h.model_dump() for h in shortlist.hotels[:4]]
        warnings: list[str] = []
    except LLMError:
        # Degrade gracefully: show the raw search hits instead of failing the trip.
        hotels = [
            HotelOption(
                name=r["title"], url=r.get("url"), why_recommended=(r.get("content") or "")[:200]
            ).model_dump()
            for r in results[:4]
        ]
        warnings = ["Hotel details are unrefined search results because the AI summary failed."]

    return {"hotels": hotels, "warnings": warnings}
