"""AviationStack flight lookup.

Note: AviationStack returns real and scheduled flights between two airports.
It does not return fares, so ticket prices in the budget are estimates.
"""

import httpx
from langchain_core.tools import tool

from app.config import Settings, get_settings
from app.errors import ConfigurationError, ExternalServiceError


def normalize_flight(item: dict) -> dict:
    dep = item.get("departure") or {}
    arr = item.get("arrival") or {}
    airline = item.get("airline") or {}
    flight = item.get("flight") or {}
    return {
        "airline": airline.get("name"),
        "flight_number": flight.get("iata") or flight.get("number"),
        "flight_status": item.get("flight_status"),
        "flight_date": item.get("flight_date"),
        "departure_airport": dep.get("airport"),
        "departure_iata": dep.get("iata"),
        "departure_terminal": dep.get("terminal"),
        "departure_time": dep.get("estimated") or dep.get("scheduled"),
        "arrival_airport": arr.get("airport"),
        "arrival_iata": arr.get("iata"),
        "arrival_terminal": arr.get("terminal"),
        "arrival_time": arr.get("estimated") or arr.get("scheduled"),
    }


def fetch_flights(
    dep_iata: str,
    arr_iata: str,
    limit: int = 5,
    flight_date: str | None = None,
    settings: Settings | None = None,
    client: httpx.Client | None = None,
) -> list[dict]:
    settings = settings or get_settings()
    if not settings.aviationstack_configured:
        raise ConfigurationError("AVIATIONSTACK_API_KEY is not set.")

    params: dict = {
        "access_key": settings.aviationstack_api_key,
        "dep_iata": dep_iata,
        "arr_iata": arr_iata,
        "limit": limit,
    }
    if flight_date and settings.aviationstack_flight_date_filter:
        params["flight_date"] = flight_date

    owns_client = client is None
    client = client or httpx.Client(timeout=settings.http_timeout_seconds)
    try:
        # Error messages deliberately omit the URL because it contains the API key.
        try:
            response = client.get(f"{settings.aviationstack_base_url}/flights", params=params)
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPStatusError as exc:
            raise ExternalServiceError(
                f"AviationStack returned HTTP {exc.response.status_code}."
            ) from None
        except httpx.HTTPError as exc:
            raise ExternalServiceError(
                f"AviationStack request failed ({type(exc).__name__})."
            ) from None
        except ValueError:
            raise ExternalServiceError("AviationStack returned invalid JSON.") from None
    finally:
        if owns_client:
            client.close()

    if isinstance(payload, dict) and payload.get("error"):
        message = (payload["error"] or {}).get("message") or "unknown error"
        raise ExternalServiceError(f"AviationStack error: {message}")

    data = payload.get("data") if isinstance(payload, dict) else None
    return [normalize_flight(item) for item in (data or []) if isinstance(item, dict)][:limit]


@tool("search_flights")
def search_flights(dep_iata: str, arr_iata: str, limit: int = 5) -> list[dict]:
    """Find flights between two airports (IATA codes) using AviationStack."""
    return fetch_flights(dep_iata, arr_iata, limit)
