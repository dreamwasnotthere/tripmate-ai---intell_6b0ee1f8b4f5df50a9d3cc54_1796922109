"""A fake chat model so tests never call Groq."""

import re

from app.schemas import (
    BudgetEstimate, DayPlan, FinalSummary, HotelOption, HotelShortlist, Itinerary, TripIntent,
)

FLIGHT = {
    "airline": "Air Test", "flight_number": "AT101", "flight_status": "scheduled",
    "flight_date": "2027-01-10", "departure_airport": "Indira Gandhi", "departure_iata": "DEL",
    "departure_terminal": "3", "departure_time": "2027-01-10T08:00:00+00:00",
    "arrival_airport": "Charles de Gaulle", "arrival_iata": "CDG", "arrival_terminal": "2E",
    "arrival_time": "2027-01-10T14:00:00+00:00",
}
HOTEL_HITS = [
    {"title": "Hotel Lumiere Paris", "url": "https://example.com/lumiere", "content": "From 150 EUR per night near the Louvre."},
    {"title": "Maison Seine", "url": "https://example.com/seine", "content": "Boutique stay in Le Marais."},
]


class _Structured:
    def __init__(self, schema, owner):
        self.schema, self.owner = schema, owner

    def invoke(self, messages, *args, **kwargs):
        return self.owner.respond(self.schema, messages)


class FakeLLM:
    def __init__(self, destination="Paris", fail_on=()):
        self.destination = destination
        self.fail_on = set(fail_on)
        self.calls: list[str] = []
        self.last_human: dict[str, str] = {}

    def with_structured_output(self, schema, **kwargs):
        return _Structured(schema, self)

    def respond(self, schema, messages):
        name = schema.__name__
        human = messages[-1].content
        self.calls.append(name)
        self.last_human[name] = human
        if name in self.fail_on:
            raise RuntimeError("simulated provider failure")

        if name == "TripIntent":
            edited = "Previous trip request" in human
            return TripIntent(
                origin_city="Delhi", origin_iata="DEL",
                destination_city=self.destination, destination_iata="CDG",
                num_days=5 if edited else 3, travelers=2, budget_amount=2000,
                currency="USD", interests=["food", "museums"], travel_style="mid-range",
            )
        if name == "HotelShortlist":
            return HotelShortlist(hotels=[HotelOption(
                name="Hotel Lumiere Paris", area="Louvre", price_per_night=150, currency="EUR",
                highlights=["Walkable"], why_recommended="Near the museums you want.",
                url="https://example.com/lumiere")])
        if name == "Itinerary":
            days = int(re.search(r'"num_days": (\d+)', human).group(1))
            return Itinerary(days=[DayPlan(day=i, title=f"Day {i} plan", morning="Museum", afternoon="Lunch",
                                           evening="Seine walk", estimated_cost=100) for i in range(1, days + 1)])
        if name == "FinalSummary":
            return FinalSummary(
                summary="A relaxed food and museum trip.",
                budget=BudgetEstimate(flights=800, accommodation=450, food=300, activities=150,
                                      local_transport=60, miscellaneous=40, total=1, currency="USD",
                                      notes="Flights are estimates."),
                recommendations=["Book museum tickets ahead.", "Use the metro."],
                travel_tips=["Carry a rain jacket."],
            )
        raise AssertionError(f"unexpected schema {name}")
