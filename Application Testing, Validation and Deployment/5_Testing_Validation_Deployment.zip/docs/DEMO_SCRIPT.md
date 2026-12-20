# Demo Script (about 6 minutes)

1. **Problem (30 s).** Planning a trip means many tabs. TripMate AI does it from one sentence.
2. **Architecture (60 s).** Show the diagram in `docs/REQUIREMENTS_AND_ARCHITECTURE.md`. Name the four agents; point out flights and hotels run in parallel.
3. **Environment (30 s).** Run `python -m scripts.check_env --live`; show all green.
4. **Web demo (150 s).** Start with `docker compose up`. Click an example chip, plan the trip, walk through flights, hotels, itinerary, budget, recommendations. Type "make it 2 days longer" and show the same session updating. Refresh and show the plan reloads.
5. **Resilience (45 s).** Remove the Tavily key, restart, plan again: the trip still works and the page warns about hotels.
6. **CLI (30 s).** `python -m scripts.cli --thread <id> "add a day trip"`.
7. **Tests (30 s).** Run `pytest`; show the pass count.
8. **Limitations (15 s).** No fares from AviationStack, all costs are estimates.
