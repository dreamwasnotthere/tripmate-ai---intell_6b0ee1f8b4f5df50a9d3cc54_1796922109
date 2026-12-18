"""Shared workflow state passed between the LangGraph agents."""

import operator
from typing import Annotated, Any, TypedDict

RESET = "__reset__"


def reduce_warnings(left: list[str] | None, right: list[str] | None) -> list[str]:
    """Append warnings from parallel agents. A leading RESET clears older runs."""
    right = right or []
    if right and right[0] == RESET:
        return list(right[1:])
    return list(left or []) + list(right)


class TripState(TypedDict, total=False):
    request: dict[str, Any]          # ParsedRequest as a dict
    flights: list[dict[str, Any]]    # written by flight_agent
    hotels: list[dict[str, Any]]     # written by hotel_agent
    itinerary: list[dict[str, Any]]  # written by itinerary_agent
    final_plan: dict[str, Any]       # written by final_agent
    warnings: Annotated[list[str], reduce_warnings]
    history: Annotated[list[str], operator.add]  # every user message in this thread
