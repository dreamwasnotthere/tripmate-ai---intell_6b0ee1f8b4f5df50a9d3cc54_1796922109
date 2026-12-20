from app.agents.final_agent import finalize_budget
from app.agents.state import RESET, reduce_warnings
from app.errors import ExternalServiceError, LLMError
from app.service import plan_trip
import pytest


def test_all_four_agents_run(graph, fake_llm):
    plan = plan_trip(graph, "Plan 3 days in Paris from Delhi for 2", "thread-test-0001")
    assert set(fake_llm.calls) == {"TripIntent", "HotelShortlist", "Itinerary", "FinalSummary"}
    assert fake_llm.calls[0] == "TripIntent" and fake_llm.calls[-1] == "FinalSummary"
    assert plan.flights[0].flight_number == "AT101"
    assert plan.hotels[0].name == "Hotel Lumiere Paris"
    assert [d.day for d in plan.itinerary] == [1, 2, 3]


def test_total_is_recomputed_from_line_items(graph):
    plan = plan_trip(graph, "Plan 3 days in Paris from Delhi for 2", "thread-test-0002")
    assert plan.budget.total == 800 + 450 + 300 + 150 + 60 + 40  # fake LLM said total=1
    assert plan.budget.within_budget is True  # 1800 <= 2000


def test_over_budget_flag():
    b = finalize_budget({"flights": 3000}, {"budget_amount": 2000, "currency": "USD"})
    assert b["total"] == 3000 and b["within_budget"] is False


def test_negative_costs_are_ignored():
    b = finalize_budget({"flights": -500, "food": 100}, {"currency": "USD"})
    assert b["total"] == 100 and b["within_budget"] is None


def test_same_thread_continues_session(graph, fake_llm):
    first = plan_trip(graph, "Plan 3 days in Paris from Delhi for 2", "thread-test-0003")
    second = plan_trip(graph, "Make it longer", "thread-test-0003")
    assert len(first.itinerary) == 3 and len(second.itinerary) == 5
    assert second.session_history == ["Plan 3 days in Paris from Delhi for 2", "Make it longer"]
    assert "Previous trip request" in fake_llm.last_human["TripIntent"]


def test_threads_are_isolated(graph):
    plan_trip(graph, "Plan 3 days in Paris from Delhi for 2", "thread-test-0004")
    other = plan_trip(graph, "Plan 3 days in Paris from Delhi for 2", "thread-test-0005")
    assert len(other.session_history) == 1


def test_flight_failure_degrades(graph, monkeypatch):
    def boom(*a, **k):
        raise ExternalServiceError("AviationStack returned HTTP 500.")

    monkeypatch.setattr("app.tools.aviationstack.fetch_flights", boom)
    plan = plan_trip(graph, "Plan 3 days in Paris from Delhi for 2", "thread-test-0006")
    assert plan.flights == [] and any("Flight search unavailable" in w for w in plan.warnings)
    assert len(plan.itinerary) == 3


def test_hotel_failure_degrades(graph, monkeypatch):
    def boom(*a, **k):
        raise ExternalServiceError("Tavily returned HTTP 429.")

    monkeypatch.setattr("app.tools.tavily_hotels.search_hotel_web", boom)
    plan = plan_trip(graph, "Plan 3 days in Paris from Delhi for 2", "thread-test-0007")
    assert plan.hotels == [] and any("Hotel research unavailable" in w for w in plan.warnings)


def test_hotel_llm_failure_falls_back_to_raw_results(graph, fake_llm):
    fake_llm.fail_on = {"HotelShortlist"}
    plan = plan_trip(graph, "Plan 3 days in Paris from Delhi for 2", "thread-test-0008")
    assert plan.hotels[0].name == "Hotel Lumiere Paris" and any("unrefined" in w for w in plan.warnings)


def test_itinerary_llm_failure_raises(graph, fake_llm):
    fake_llm.fail_on = {"Itinerary"}
    with pytest.raises(LLMError):
        plan_trip(graph, "Plan 3 days in Paris from Delhi for 2", "thread-test-0009")


def test_warnings_reducer():
    assert reduce_warnings(["a"], ["b"]) == ["a", "b"]
    assert reduce_warnings(["a"], [RESET, "b"]) == ["b"]
    assert reduce_warnings(None, None) == []


def test_old_warnings_do_not_leak_into_next_run(graph, monkeypatch):
    def boom(*a, **k):
        raise ExternalServiceError("down")

    monkeypatch.setattr("app.tools.aviationstack.fetch_flights", boom)
    assert plan_trip(graph, "Plan 3 days in Paris from Delhi for 2", "thread-test-0010").warnings
    monkeypatch.setattr("app.tools.aviationstack.fetch_flights", lambda *a, **k: [])
    again = plan_trip(graph, "Plan 3 days in Paris from Delhi for 2", "thread-test-0010")
    assert not any("unavailable" in w for w in again.warnings)
