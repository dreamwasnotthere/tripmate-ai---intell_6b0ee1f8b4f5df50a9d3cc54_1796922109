# TripMate AI

TripMate AI is a natural-language, multi-agent travel planning prototype. A user describes a trip in plain English; the application parses the request, researches flight schedules and hotels, generates a day-by-day itinerary, and returns an itemised estimated budget.

## What it does

- Parses a free-text trip request with Groq into structured travel details.
- Runs flight and hotel research as parallel LangGraph branches.
- Uses AviationStack for flight schedules and Tavily for hotel web research.
- Uses specialised itinerary and final-summary agents to produce the plan.
- Validates request and response data with Pydantic.
- Supports session continuation through a `thread_id`.
- Persists graph checkpoints in PostgreSQL when configured; local development can use in-memory state.
- Exposes a browser UI, FastAPI endpoints, and a CLI.
- Returns warnings when flight or hotel research is unavailable instead of discarding the entire plan.

## Requirements

- Python 3.10 or newer (Python 3.12 is used by the Docker image).
- API keys for Groq, AviationStack, and Tavily for full live functionality.
- PostgreSQL for durable sessions (optional for local development).
- Docker and Docker Compose for the containerised setup.
- Node.js only for the optional frontend smoke test.

## Local setup

Run all commands in this section from this directory (`tripmate-ai-complete/`).

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
cp .env.example .env
```

Edit `.env` and provide:

- `GROQ_API_KEY`
- `AVIATIONSTACK_API_KEY`
- `TAVILY_API_KEY`

For PostgreSQL-backed sessions, set `DATABASE_URL` to a reachable PostgreSQL connection string and `REQUIRE_DATABASE=true`. When developing without PostgreSQL, leave `DATABASE_URL` empty and keep `REQUIRE_DATABASE=false`. In-memory sessions are lost when the application process restarts.

### Validate configuration

```bash
python -m scripts.check_env
```

The default check validates local configuration and dependencies. Use `python -m scripts.check_env --live` only when you intend to make live provider and database checks; it may consume API quota.

### Run the web application

```bash
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. API documentation is at http://127.0.0.1:8000/docs and service status is at http://127.0.0.1:8000/health.

## Docker Compose

Create and configure `.env` first, then run:

```bash
docker compose up --build
```

The app is served on port 8000 and Compose starts PostgreSQL with a persistent named volume. Stop with `docker compose down`. Use `docker compose down -v` only if you intentionally want to delete the local database volume and its data.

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
| POST | `/api/plan` | Generate or continue a trip plan |
| GET | `/api/sessions/{thread_id}` | Retrieve a saved plan |
| GET | `/docs` | Swagger UI |

Example `POST /api/plan` body:

```json
{
  "query": "Plan a 4-day trip from Delhi to Goa for 2 people, budget 50000 INR, with beaches and seafood.",
  "thread_id": "optional-session-id"
}
```

The `thread_id` is optional when creating a new session. Reuse the returned ID to continue the same trip.

## Tests

```bash
pytest
node tests/frontend/ui_smoke.js
```

Python tests use fake model responses and mocked external HTTP calls; they do not validate live provider credentials or live data. The frontend smoke test requires Node.js but no npm package installation.

## Project layout

```text
app/
  agents/       flight, hotel, itinerary, and final agents; shared graph state
  tools/        AviationStack and Tavily integrations
  templates/    Jinja2 HTML templates
  static/       CSS theme and browser JavaScript
  main.py       FastAPI application and routes
  graph.py      LangGraph workflow
  parser.py     Natural-language request parsing
  schemas.py    Pydantic request and response models
  service.py    Application service layer
  db.py         PostgreSQL/in-memory checkpoint handling
scripts/
  cli.py
  check_env.py
tests/
  API, graph, schema, tool, and frontend smoke tests
docs/
  requirements, architecture, test plan, demo script, project report
```

## Known limitations

- AviationStack returns flight schedules/status, not guaranteed ticket fares.
- Hotel information is based on web-search results and is not a booking or availability guarantee.
- Budget figures are estimates. Verify prices and availability directly before booking.
- No booking, payment, authentication, or production-grade rate limiting is implemented.
- Groq model availability can change; update `GROQ_MODEL` in `.env` if the configured model is retired.

## Academic deliverables

See [Requirements and Architecture](docs/REQUIREMENTS_AND_ARCHITECTURE.md), [Project Report](docs/PROJECT_REPORT.md), [Test Plan](docs/TEST_PLAN.md), [Demo Script](docs/DEMO_SCRIPT.md), and [Submission Checklist](docs/SUBMISSION_CHECKLIST.md).
