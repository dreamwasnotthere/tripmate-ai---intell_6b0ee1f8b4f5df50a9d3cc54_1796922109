"""Command-line interface.

  python -m scripts.cli "4 days in Goa from Delhi for 2, 50000 INR"
  python -m scripts.cli --thread my-session-01 "make it 6 days"
  python -m scripts.cli --interactive
"""

import argparse
import json
import logging
import sys

from app.config import get_settings
from app.db import create_checkpointer
from app.errors import TripMateError
from app.graph import build_graph
from app.schemas import TripResponse
from app.service import plan_trip


def render(plan: TripResponse) -> str:
    cur = plan.budget.currency
    out = [f"\nSession: {plan.thread_id}", "", plan.summary, ""]
    if plan.flights:
        out.append("FLIGHTS")
        for f in plan.flights:
            out.append(
                f"  {f.flight_number or '?':8} {f.airline or '?':24} "
                f"{f.departure_iata or '?'} -> {f.arrival_iata or '?'}  {f.flight_status or ''}"
            )
        out.append("")
    if plan.hotels:
        out.append("HOTELS")
        for h in plan.hotels:
            price = f" ~{h.price_per_night:,.0f} {h.currency or cur}/night" if h.price_per_night else ""
            out.append(f"  {h.name}{price}")
            if h.why_recommended:
                out.append(f"    {h.why_recommended}")
        out.append("")
    out.append("ITINERARY")
    for d in plan.itinerary:
        out.append(f"  Day {d.day}{' (' + d.date + ')' if d.date else ''}: {d.title}")
        out.append(f"    Morning:   {d.morning}")
        out.append(f"    Afternoon: {d.afternoon}")
        out.append(f"    Evening:   {d.evening}")
    b = plan.budget
    out += ["", f"BUDGET ({cur})"]
    for label in ("flights", "accommodation", "food", "activities", "local_transport", "miscellaneous"):
        out.append(f"  {label.replace('_', ' '):16}{getattr(b, label):>12,.0f}")
    out.append(f"  {'TOTAL':16}{b.total:>12,.0f}")
    if b.within_budget is not None:
        out.append("  " + ("Within your budget." if b.within_budget else "Over your budget."))
    if plan.recommendations:
        out += ["", "RECOMMENDATIONS"] + [f"  - {r}" for r in plan.recommendations]
    if plan.warnings:
        out += ["", "NOTES"] + [f"  ! {w}" for w in plan.warnings]
    out += ["", plan.disclaimer]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TripMate AI command-line planner")
    parser.add_argument("query", nargs="?", help="your trip request in plain English")
    parser.add_argument("--thread", help="session ID to continue (8-64 letters, digits, - or _)")
    parser.add_argument("--json", action="store_true", help="print raw JSON")
    parser.add_argument("--interactive", action="store_true", help="keep refining in one session")
    args = parser.parse_args(argv)

    if not args.query and not args.interactive:
        parser.error("give a query or use --interactive")

    logging.basicConfig(level=logging.WARNING)
    handle = create_checkpointer(get_settings())
    print(f"[checkpoint backend: {handle.backend}]", file=sys.stderr)
    graph = build_graph(handle.saver)
    thread = args.thread

    try:
        query = args.query
        while True:
            if not query:
                try:
                    query = input("\nYour trip request (blank to quit): ").strip()
                except EOFError:
                    break
                if not query:
                    break
            try:
                plan = plan_trip(graph, query, thread)
            except TripMateError as exc:
                print(f"Error: {exc}", file=sys.stderr)
                if not args.interactive:
                    return 1
            else:
                thread = plan.thread_id
                print(plan.model_dump_json(indent=2) if args.json else render(plan))
            if not args.interactive:
                break
            query = None
    finally:
        handle.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
