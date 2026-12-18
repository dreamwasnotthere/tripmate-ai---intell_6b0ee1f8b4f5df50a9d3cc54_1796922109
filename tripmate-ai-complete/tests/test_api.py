from app.errors import ExternalServiceError

QUERY = {"query": "Plan a 3 day trip from Delhi to Paris for 2 people, budget 2000 USD"}


def test_health_shape(client):
    body = client.get("/health").json()
    assert body["status"] in {"ok", "degraded"}
    assert set(body["services"]) == {"llm", "aviationstack", "tavily", "database"}
    assert body["services"]["database"]["backend"] == "memory"


def test_home_page_has_every_control(client):
    html = client.get("/").text
    for element in ('id="trip-form"', 'id="plan-btn"', 'id="new-trip-btn"', 'id="copy-thread-btn"',
                    'id="load-session-btn"', 'id="download-btn"', 'id="print-btn"', 'data-example='):
        assert element in html, element


def test_static_assets_served(client):
    assert client.get("/static/js/app.js").status_code == 200
    assert client.get("/static/css/style.css").status_code == 200


def test_plan_returns_all_sections(client):
    res = client.post("/api/plan", json=QUERY)
    assert res.status_code == 200
    body = res.json()
    assert len(body["thread_id"]) >= 8
    assert body["request"]["destination_city"] == "Paris"
    assert len(body["flights"]) == 1 and len(body["hotels"]) == 1
    assert len(body["itinerary"]) == 3
    assert body["budget"]["total"] == 1800
    assert body["recommendations"] and body["disclaimer"]


def test_plan_validation_errors(client):
    assert client.post("/api/plan", json={"query": "hi"}).status_code == 422
    assert client.post("/api/plan", json={}).status_code == 422
    assert client.post("/api/plan", json={"query": QUERY["query"], "thread_id": "bad id!"}).status_code == 422
    assert client.post("/api/plan", content="not json", headers={"content-type": "application/json"}).status_code == 422


def test_unknown_destination_is_422_with_help(client, fake_llm):
    fake_llm.destination = ""
    res = client.post("/api/plan", json={"query": "I want to travel somewhere nice"})
    assert res.status_code == 422
    assert res.json()["error"] == "request_not_understood" and "destination" in res.json()["detail"]


def test_llm_failure_is_502(client, fake_llm):
    fake_llm.fail_on = {"Itinerary"}
    res = client.post("/api/plan", json=QUERY)
    assert res.status_code == 502 and res.json()["error"] == "llm_error"


def test_parser_failure_is_502(client, fake_llm):
    fake_llm.fail_on = {"TripIntent"}
    assert client.post("/api/plan", json=QUERY).status_code == 502


def test_external_api_outage_still_returns_plan(client, monkeypatch):
    def boom(*a, **k):
        raise ExternalServiceError("AviationStack returned HTTP 503.")

    monkeypatch.setattr("app.tools.aviationstack.fetch_flights", boom)
    res = client.post("/api/plan", json=QUERY)
    assert res.status_code == 200 and any("Flight" in w for w in res.json()["warnings"])


def test_session_roundtrip_and_continuation(client):
    first = client.post("/api/plan", json=QUERY).json()
    tid = first["thread_id"]
    saved = client.get(f"/api/sessions/{tid}")
    assert saved.status_code == 200 and saved.json()["summary"] == first["summary"]

    second = client.post("/api/plan", json={"query": "make it longer please", "thread_id": tid}).json()
    assert second["thread_id"] == tid and len(second["itinerary"]) == 5
    assert len(second["session_history"]) == 2


def test_unknown_session_404_and_bad_id_422(client):
    assert client.get("/api/sessions/does-not-exist-1").status_code == 404
    assert client.get("/api/sessions/bad id").status_code in (404, 422)
    assert client.get("/api/sessions/x").status_code == 422


def test_response_never_contains_api_keys(client, monkeypatch):
    body = client.post("/api/plan", json=QUERY).text + client.get("/health").text
    assert "api_key" not in body.lower() and "access_key" not in body.lower()
