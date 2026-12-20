"""Orchestration shared by the REST API and the CLI."""

import logging
import uuid
from typing import Any

from app.agents.state import RESET
from app.errors import TripMateError, WorkflowError
from app.parser import parse_travel_request
from app.schemas import ParsedRequest, TripResponse

logger = logging.getLogger(__name__)


def _config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


def get_session_values(graph, thread_id: str) -> dict[str, Any]:
    snapshot = graph.get_state(_config(thread_id))
    return dict(snapshot.values) if snapshot and snapshot.values else {}


def build_response(thread_id: str, values: dict[str, Any]) -> TripResponse:
    plan = values["final_plan"]
    return TripResponse(
        thread_id=thread_id,
        request=ParsedRequest.model_validate(values["request"]),
        summary=plan["summary"],
        flights=plan["flights"],
        hotels=plan["hotels"],
        itinerary=plan["itinerary"],
        budget=plan["budget"],
        recommendations=plan["recommendations"],
        travel_tips=plan["travel_tips"],
        warnings=list(values.get("warnings") or []),
        disclaimer=plan["disclaimer"],
        session_history=list(values.get("history") or []),
    )


def plan_trip(graph, query: str, thread_id: str | None = None) -> TripResponse:
    thread_id = thread_id or uuid.uuid4().hex

    previous = None
    try:
        previous = get_session_values(graph, thread_id).get("request")
    except Exception:  # noqa: BLE001 - a checkpoint read failure must not block planning
        logger.warning("Could not read previous session state", exc_info=True)

    parsed = parse_travel_request(query, previous)

    initial = {
        "request": parsed.model_dump(mode="json"),
        "history": [query],
        "warnings": [RESET],
        # clear outputs so a failed run can never show a stale plan
        "flights": [],
        "hotels": [],
        "itinerary": [],
        "final_plan": {},
    }
    try:
        values = graph.invoke(initial, _config(thread_id))
    except TripMateError:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.exception("Workflow failed")
        raise WorkflowError(
            f"The planning workflow failed unexpectedly ({type(exc).__name__})."
        ) from exc

    return build_response(thread_id, values)
