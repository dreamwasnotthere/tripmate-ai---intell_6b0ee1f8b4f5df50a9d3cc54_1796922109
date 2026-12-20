"""Agent 3: day-by-day itinerary generation."""

import json
from datetime import date, timedelta

from app.agents.state import TripState
from app.llm import structured_invoke
from app.prompts import ITINERARY_SYSTEM
from app.schemas import DayPlan, Itinerary


def itinerary_agent(state: TripState) -> dict:
    request = state["request"]
    num_days = int(request["num_days"])

    context = {
        "request": request,
        "flights": [
            {k: f.get(k) for k in ("airline", "flight_number", "departure_time", "arrival_time")}
            for f in (state.get("flights") or [])[:3]
        ],
        "hotels": [
            {"name": h.get("name"), "area": h.get("area")} for h in (state.get("hotels") or [])
        ],
    }
    human = f"Plan exactly {num_days} days.\n\n" + json.dumps(context, default=str)
    result = structured_invoke(Itinerary, ITINERARY_SYSTEM, human)

    warnings: list[str] = []
    days = list(result.days)
    if len(days) > num_days:
        days = days[:num_days]
    elif len(days) < num_days:
        warnings.append(
            f"The itinerary covers {len(days)} of {num_days} days. Ask for an update to fill the rest."
        )

    start = request.get("start_date")
    start_date = date.fromisoformat(start) if start else None

    plans = []
    for index, day in enumerate(days, start=1):
        plan = DayPlan.model_validate(day.model_dump())
        plan.day = index
        if start_date:
            plan.date = (start_date + timedelta(days=index - 1)).isoformat()
        plans.append(plan.model_dump())

    return {"itinerary": plans, "warnings": warnings}
