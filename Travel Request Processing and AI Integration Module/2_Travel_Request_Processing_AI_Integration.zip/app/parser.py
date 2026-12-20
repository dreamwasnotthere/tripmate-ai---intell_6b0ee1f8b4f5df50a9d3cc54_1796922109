"""Natural-language request -> validated ParsedRequest."""

import json
from datetime import date

from pydantic import ValidationError

from app.errors import RequestParseError
from app.llm import structured_invoke
from app.prompts import PARSER_SYSTEM
from app.schemas import ParsedRequest, TripIntent


def _friendly(exc: ValidationError) -> str:
    fields = {str(e["loc"][0]) for e in exc.errors() if e.get("loc")}
    if "destination_city" in fields:
        return (
            "I couldn't tell where you want to go. Name a destination, "
            "for example: \"4 days in Goa for two people, budget 50,000 INR\"."
        )
    details = "; ".join(
        f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors()
    )
    return f"I couldn't understand part of that request ({details}). Please rephrase it."


def parse_travel_request(
    query: str, previous: dict | None = None, today: date | None = None
) -> ParsedRequest:
    today = today or date.today()
    parts = [f"Today's date: {today.isoformat()}"]
    if previous:
        parts.append("Previous trip request:\n" + json.dumps(previous, default=str))
    parts.append("Traveller message:\n" + query)

    intent = structured_invoke(TripIntent, PARSER_SYSTEM, "\n\n".join(parts))
    try:
        return ParsedRequest.model_validate(intent.model_dump())
    except ValidationError as exc:
        raise RequestParseError(_friendly(exc)) from exc
