"""Agent 4: final response (summary, budget, recommendations)."""

import json

from app.agents.state import TripState
from app.llm import structured_invoke
from app.prompts import FINAL_SYSTEM
from app.schemas import FinalSummary

DISCLAIMER = (
    "Costs are AI-generated estimates, not quotes. Check flight schedules, hotel "
    "prices and entry requirements with the providers before you book."
)


def finalize_budget(budget: dict, request: dict) -> dict:
    """Recompute the total in code so it always matches the line items."""
    parts = ("flights", "accommodation", "food", "activities", "local_transport", "miscellaneous")
    total = round(sum(max(float(budget.get(p) or 0), 0) for p in parts), 2)
    budget = {**budget, "total": total, "currency": request.get("currency") or budget.get("currency", "USD")}
    limit = request.get("budget_amount")
    budget["within_budget"] = (total <= float(limit)) if limit else None
    return budget


def final_agent(state: TripState) -> dict:
    request = state["request"]
    context = {
        "request": request,
        "flights": (state.get("flights") or [])[:3],
        "hotels": state.get("hotels") or [],
        "itinerary": state.get("itinerary") or [],
        "known_issues": state.get("warnings") or [],
    }
    result = structured_invoke(FinalSummary, FINAL_SYSTEM, json.dumps(context, default=str))

    plan = {
        "summary": result.summary.strip(),
        "flights": state.get("flights") or [],
        "hotels": state.get("hotels") or [],
        "itinerary": state.get("itinerary") or [],
        "budget": finalize_budget(result.budget.model_dump(), request),
        "recommendations": [r.strip() for r in result.recommendations if r.strip()],
        "travel_tips": [t.strip() for t in result.travel_tips if t.strip()],
        "disclaimer": DISCLAIMER,
    }
    return {"final_plan": plan}
