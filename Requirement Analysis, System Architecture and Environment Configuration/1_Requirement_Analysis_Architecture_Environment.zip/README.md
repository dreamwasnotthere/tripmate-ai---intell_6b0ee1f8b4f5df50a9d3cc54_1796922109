# TripMate AI

Multi-agent travel planner. Type a trip in plain English; four LangGraph agents research flights and hotels, write a day-by-day itinerary and estimate the budget. Sessions are checkpointed in PostgreSQL so you can keep refining a trip.

```
Browser / CLI -> FastAPI -> request parser (Groq) -> LangGraph
                                   +- flight_agent  (AviationStack) --+
                                   +- hotel_agent   (Tavily + Groq) --+-> itinerary_agent -> final_agent
                                   PostgreSQL checkpointer (thread_id) <-+
```

## Quick start (local)

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                                   # then add your keys
python -m scripts.check_env                            # verifies packages, keys, PostgreSQL
uvicorn app.main:app --reload                          # open http://127.0.0.1:8000
```

You need keys for [Groq](https://console.groq.com), [AviationStack](https://aviationstack.com) and [Tavily](https://tavily.com). PostgreSQL is optional locally: without `DATABASE_URL` sessions live in memory and the UI says so.

Local PostgreSQL in one line:
`docker run -d --name tripmate-db -e POSTGRES_USER=tripmate -e POSTGRES_PASSWORD=tripmate -e POSTGRES_DB=tripmate -p 5432:5432 postgres:16-alpine`

## Docker

```bash
cp .env.example .env        # add keys
docker compose up --build   # app on http://localhost:8000, PostgreSQL included
```

## CLI

```bash
python -m scripts.cli "4 days in Goa from Delhi for 2, 50000 INR, beaches and seafood"
python -m scripts.cli --thread my-trip-001 "make it 6 days"
python -m scripts.cli --interactive
```

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Web interface |
| GET | `/health` | Service and database status |
| POST | `/api/plan` | `{"query": "...", "thread_id": "optional"}` returns the full plan |
| GET | `/api/sessions/{thread_id}` | Reload a saved plan |
| GET | `/docs` | Swagger UI |

Errors: `422` invalid input or no destination found, `502` AI model or external API failure, `503` missing API key, `500` unexpected workflow failure.

## Tests

```bash
pytest
```

Also run `node tests/frontend/ui_smoke.js` to exercise every button in the UI logic (needs only Node).

The suite uses a fake LLM and mocked HTTP, so it needs no API keys or network. See `docs/TEST_PLAN.md` for the manual end-to-end checklist.

## Project layout

```
app/            main.py (FastAPI)  service.py  parser.py  llm.py  prompts.py  graph.py  db.py
app/agents/     flight_agent  hotel_agent  itinerary_agent  final_agent  state
app/tools/      aviationstack  tavily_hotels
app/templates/  Jinja2 pages        app/static/  CSS and JS
scripts/        cli.py  check_env.py
tests/          unit, API and workflow tests
docs/           requirements and architecture, test plan, demo script
```

## Known limitations

- AviationStack returns flight schedules and status, not fares. Flight costs in the budget are AI estimates.
- Hotel prices come only from Tavily snippets; when a price is not listed the UI says so.
- All costs are estimates. Verify before booking.
- Groq retires models periodically; change `GROQ_MODEL` in `.env` if one is withdrawn.

## Deliverable map

| # | Deliverable | Main files |
|---|---|---|
| 1 | Requirements, architecture, environment | `docs/REQUIREMENTS_AND_ARCHITECTURE.md`, `requirements.txt`, `.env.example`, `app/config.py`, `app/db.py`, `scripts/check_env.py` |
| 2 | Request processing and AI integration | `app/main.py`, `app/schemas.py`, `app/parser.py`, `app/llm.py`, `app/prompts.py`, `app/service.py` |
| 3 | Multi-agent workflow and external APIs | `app/graph.py`, `app/agents/`, `app/tools/`, `app/db.py` |
| 4 | Web interface | `app/templates/`, `app/static/` |
| 5 | Testing and deployment | `tests/`, `Dockerfile`, `docker-compose.yml`, `docs/TEST_PLAN.md`, `docs/DEMO_SCRIPT.md` |
