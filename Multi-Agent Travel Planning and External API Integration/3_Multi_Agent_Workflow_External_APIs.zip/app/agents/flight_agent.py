"""Agent 1: flight research (AviationStack)."""

import logging

from app.agents.state import TripState
from app.config import get_settings
from app.errors import ConfigurationError, ExternalServiceError
from app.schemas import FlightOption
from app.tools import search_flights

logger = logging.getLogger(__name__)


def flight_agent(state: TripState) -> dict:
    request = state["request"]
    dep, arr = request.get("origin_iata"), request.get("destination_iata")

    if not dep or not arr:
        return {
            "flights": [],
            "warnings": [
                "Flight search skipped: I need both a departure city and a destination "
                "with recognisable airports. Mention where you are travelling from."
            ],
        }

    try:
        raw = search_flights.invoke(
            {"dep_iata": dep, "arr_iata": arr, "limit": get_settings().max_flights}
        )
    except (ExternalServiceError, ConfigurationError) as exc:
        logger.warning("flight_agent degraded: %s", exc)
        return {"flights": [], "warnings": [f"Flight search unavailable: {exc}"]}

    flights = [FlightOption.model_validate(item).model_dump() for item in raw]
    warnings = [] if flights else [f"No flights were found from {dep} to {arr} right now."]
    return {"flights": flights, "warnings": warnings}
