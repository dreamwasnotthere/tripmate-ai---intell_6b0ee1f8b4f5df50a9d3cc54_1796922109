"""Pydantic models: API contract, parsed trip request, and LLM output schemas."""

from datetime import date, timedelta
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator

THREAD_ID_PATTERN = r"^[A-Za-z0-9_-]{8,64}$"
MAX_TRIP_DAYS = 21


# --------------------------------------------------------------------------
# API input
# --------------------------------------------------------------------------
class TripRequest(BaseModel):
    """Body of POST /api/plan."""

    query: str = Field(..., min_length=10, max_length=2000)
    thread_id: str | None = Field(default=None, pattern=THREAD_ID_PATTERN)

    @field_validator("thread_id", mode="before")
    @classmethod
    def blank_thread_is_none(cls, value: Any) -> Any:
        if isinstance(value, str) and not value.strip():
            return None
        return value.strip() if isinstance(value, str) else value

    @field_validator("query")
    @classmethod
    def tidy_query(cls, value: str) -> str:
        value = " ".join(value.split())
        if len(value) < 10:
            raise ValueError("Describe your trip in at least 10 characters.")
        return value


# --------------------------------------------------------------------------
# Trip request as understood by the system
# --------------------------------------------------------------------------
class TripIntent(BaseModel):
    """Lenient schema the LLM fills in. Validated strictly into ParsedRequest."""

    origin_city: str | None = None
    origin_iata: str | None = None
    destination_city: str = ""
    destination_iata: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    num_days: int | None = None
    travelers: int = 1
    budget_amount: float | None = None
    currency: str = "USD"
    interests: list[str] = Field(default_factory=list)
    travel_style: str | None = None
    notes: str | None = None


class ParsedRequest(BaseModel):
    origin_city: str | None = None
    origin_iata: str | None = None
    destination_city: str
    destination_iata: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    num_days: int | None = Field(default=None, ge=1)
    travelers: int = Field(default=1, ge=1, le=20)
    budget_amount: float | None = Field(default=None, gt=0)
    currency: str = "USD"
    interests: list[str] = Field(default_factory=list)
    travel_style: str | None = None
    notes: str | None = None

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def blank_date_is_none(cls, value: Any) -> Any:
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("num_days", "budget_amount", mode="before")
    @classmethod
    def non_positive_is_none(cls, value: Any) -> Any:
        try:
            return None if value is None or float(value) <= 0 else value
        except (TypeError, ValueError):
            return None

    @field_validator("travelers", mode="before")
    @classmethod
    def missing_travellers_is_one(cls, value: Any) -> Any:
        try:
            return 1 if int(value) < 1 else value
        except (TypeError, ValueError):
            return 1

    @field_validator("destination_city")
    @classmethod
    def destination_required(cls, value: str) -> str:
        value = (value or "").strip()
        if not value:
            raise ValueError("destination is required")
        return value

    @field_validator("origin_city", "travel_style", "notes", mode="before")
    @classmethod
    def blank_to_none(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip() or None
        return value

    @field_validator("origin_iata", "destination_iata", mode="before")
    @classmethod
    def clean_iata(cls, value: Any) -> str | None:
        if not isinstance(value, str):
            return None
        value = value.strip().upper()
        return value if len(value) == 3 and value.isalpha() else None

    @field_validator("currency", mode="before")
    @classmethod
    def clean_currency(cls, value: Any) -> str:
        if isinstance(value, str) and len(value.strip()) == 3 and value.strip().isalpha():
            return value.strip().upper()
        return "USD"

    @field_validator("interests", mode="before")
    @classmethod
    def clean_interests(cls, value: Any) -> list[str]:
        if not value:
            return []
        return [str(v).strip().lower() for v in value if str(v).strip()][:8]

    @model_validator(mode="after")
    def reconcile_dates(self) -> "ParsedRequest":
        if self.start_date and self.end_date:
            if self.end_date < self.start_date:
                raise ValueError("end_date is before start_date")
            self.num_days = (self.end_date - self.start_date).days + 1
        elif self.start_date and self.num_days:
            self.end_date = self.start_date + timedelta(days=self.num_days - 1)
        if self.num_days is None:
            self.num_days = 3
        if self.num_days > MAX_TRIP_DAYS:
            raise ValueError(f"trips are limited to {MAX_TRIP_DAYS} days")
        return self


# --------------------------------------------------------------------------
# Agent outputs
# --------------------------------------------------------------------------
class FlightOption(BaseModel):
    airline: str | None = None
    flight_number: str | None = None
    flight_status: str | None = None
    flight_date: str | None = None
    departure_airport: str | None = None
    departure_iata: str | None = None
    departure_terminal: str | None = None
    departure_time: str | None = None
    arrival_airport: str | None = None
    arrival_iata: str | None = None
    arrival_terminal: str | None = None
    arrival_time: str | None = None


class HotelOption(BaseModel):
    name: str
    area: str | None = None
    price_per_night: float | None = None
    currency: str | None = None
    highlights: list[str] = Field(default_factory=list)
    why_recommended: str | None = None
    url: str | None = None


class HotelShortlist(BaseModel):
    hotels: list[HotelOption] = Field(default_factory=list)


class DayPlan(BaseModel):
    day: int = 0
    date: str | None = None
    title: str = ""
    morning: str = ""
    afternoon: str = ""
    evening: str = ""
    estimated_cost: float = 0
    notes: str | None = None


class Itinerary(BaseModel):
    days: list[DayPlan] = Field(default_factory=list)


class BudgetEstimate(BaseModel):
    flights: float = 0
    accommodation: float = 0
    food: float = 0
    activities: float = 0
    local_transport: float = 0
    miscellaneous: float = 0
    total: float = 0
    currency: str = "USD"
    notes: str | None = None
    within_budget: bool | None = None


class FinalSummary(BaseModel):
    summary: str
    budget: BudgetEstimate
    recommendations: list[str] = Field(default_factory=list)
    travel_tips: list[str] = Field(default_factory=list)


# --------------------------------------------------------------------------
# API output
# --------------------------------------------------------------------------
class TripResponse(BaseModel):
    thread_id: str
    request: ParsedRequest
    summary: str
    flights: list[FlightOption]
    hotels: list[HotelOption]
    itinerary: list[DayPlan]
    budget: BudgetEstimate
    recommendations: list[str]
    travel_tips: list[str]
    warnings: list[str]
    disclaimer: str
    session_history: list[str]
