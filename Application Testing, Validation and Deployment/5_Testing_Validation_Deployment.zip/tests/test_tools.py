import httpx
import pytest

from app.config import Settings
from app.errors import ConfigurationError, ExternalServiceError
from app.tools.aviationstack import fetch_flights
from app.tools.tavily_hotels import search_hotel_web

KEY = "SECRET-KEY-123"


def client_for(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def settings(**kw):
    return Settings(_env_file=None, aviationstack_api_key=KEY, tavily_api_key=KEY, **kw)


def test_flights_are_normalised():
    def handler(request):
        assert request.url.params["dep_iata"] == "DEL" and request.url.params["arr_iata"] == "CDG"
        return httpx.Response(200, json={"data": [{
            "flight_date": "2027-01-10", "flight_status": "scheduled",
            "departure": {"airport": "Indira Gandhi", "iata": "DEL", "scheduled": "2027-01-10T08:00:00+00:00"},
            "arrival": {"airport": "CDG", "iata": "CDG", "estimated": "2027-01-10T14:00:00+00:00"},
            "airline": {"name": "Air Test"}, "flight": {"iata": "AT101"},
        }, {"departure": None, "arrival": None}]})

    flights = fetch_flights("DEL", "CDG", 5, settings=settings(), client=client_for(handler))
    assert flights[0]["flight_number"] == "AT101"
    assert flights[0]["arrival_time"].startswith("2027-01-10T14")
    assert flights[1]["airline"] is None  # missing nested data does not crash


def test_flights_respect_limit():
    data = [{"flight": {"iata": f"X{i}"}} for i in range(10)]
    got = fetch_flights("A", "B", 3, settings=settings(), client=client_for(lambda r: httpx.Response(200, json={"data": data})))
    assert len(got) == 3


def test_flights_api_error_payload():
    handler = lambda r: httpx.Response(200, json={"error": {"code": "usage_limit_reached", "message": "limit reached"}})
    with pytest.raises(ExternalServiceError, match="limit reached"):
        fetch_flights("DEL", "CDG", settings=settings(), client=client_for(handler))


def test_flights_http_error_does_not_leak_key():
    with pytest.raises(ExternalServiceError) as err:
        fetch_flights("DEL", "CDG", settings=settings(), client=client_for(lambda r: httpx.Response(500)))
    assert "500" in str(err.value) and KEY not in str(err.value)


def test_flights_network_error_does_not_leak_key():
    def handler(request):
        raise httpx.ConnectError("boom", request=request)

    with pytest.raises(ExternalServiceError) as err:
        fetch_flights("DEL", "CDG", settings=settings(), client=client_for(handler))
    assert KEY not in str(err.value)


def test_flights_invalid_json():
    with pytest.raises(ExternalServiceError):
        fetch_flights("DEL", "CDG", settings=settings(), client=client_for(lambda r: httpx.Response(200, text="<html>")))


def test_flights_missing_key():
    with pytest.raises(ConfigurationError):
        fetch_flights("DEL", "CDG", settings=Settings(_env_file=None, aviationstack_api_key=""))


def test_hotels_search_cleans_results():
    def handler(request):
        assert request.headers["authorization"] == f"Bearer {KEY}"
        return httpx.Response(200, json={"results": [
            {"title": "Hotel A", "url": "https://a.example", "content": "x" * 2000},
            {"title": "", "url": "https://skip.example"},
        ]})

    hits = search_hotel_web("hotels in Paris", 6, settings=settings(), client=client_for(handler))
    assert len(hits) == 1 and len(hits[0]["content"]) == 800


def test_hotels_http_error():
    with pytest.raises(ExternalServiceError, match="401"):
        search_hotel_web("x", settings=settings(), client=client_for(lambda r: httpx.Response(401)))


def test_hotels_missing_key():
    with pytest.raises(ConfigurationError):
        search_hotel_web("x", settings=Settings(_env_file=None, tavily_api_key=""))
