# TripMate AI

**An AI-powered, multi-agent travel planning assistant.** Describe a trip in natural language and TripMate AI coordinates specialised agents to research flight schedules and hotels, create a day-by-day itinerary, and estimate a travel budget.

> Academic project / prototype. It does not book flights or hotels, process payments, or guarantee availability or prices. Always verify details with the provider before travelling.

## Highlights

- Natural-language trip requests, parsed into structured travel requirements.
- Four specialised LangGraph agents: flight research, hotel research, itinerary generation, and final plan/budget generation.
- Flight schedule lookup through AviationStack (not a live airfare source).
- Hotel research through Tavily web search, with results dependent on the indexed pages returned.
- Parallel flight and hotel research branches.
- Day-by-day itinerary, recommendations, travel tips, and itemised estimated budget.
- Session continuation using a `thread_id`, with PostgreSQL-backed LangGraph checkpoints when configured.
- Browser interface, REST API, and command-line interface.
- Graceful degradation: an unavailable flight or hotel provider can produce a warning while the rest of the workflow continues.
- Automated tests with mocked LLM and external API responses.

## Architecture

```mermaid
flowchart TD
    U[Browser / CLI / API client] --> A[FastAPI]
    A --> P[Request parser - Groq]
    P --> G[LangGraph workflow]
    G --> F[Flight agent - AviationStack]
    G --> H[Hotel agent - Tavily + Groq]
    F --> I[Itinerary agent - Groq]
    H --> I
    I --> Z[Final agent - Groq]
    Z --> R[Structured trip response]
    G <--> D[(PostgreSQL checkpointer)]
```

Flight and hotel research are separate branches of the graph and can run in parallel. The itinerary and final-plan stages use the collected state to assemble the response.

## Technology stack

| Area | Technology |
|---|---|
| Language | Python |
| API and web server | FastAPI, Uvicorn |
| AI model provider | Groq |
| Agent orchestration | LangGraph, LangChain Core |
| Flight schedule data | AviationStack REST API |
| Hotel web research | Tavily |
| Data validation and settings | Pydantic, pydantic-settings |
| Persistence | PostgreSQL, LangGraph PostgreSQL checkpointer |
| Browser UI | Jinja2, HTML, CSS, vanilla JavaScript |
| Packaging | Docker, Docker Compose |
| Tests | pytest, Node.js UI smoke test |

## Repository structure

```text
.
├── README.md
├── .gitignore
├── .github/
│   └── workflows/
│       └── ci.yml
└── tripmate-ai-complete/
    ├── .env.example
    ├── .dockerignore
    ├── Dockerfile
    ├── docker-compose.yml
    ├── requirements.txt
    ├── requirements-dev.txt
    ├── README.md
    ├── app/
    │   ├── agents/       # Four specialised workflow agents and shared state
    │   ├── tools/        # AviationStack and Tavily integrations
    │   ├── templates/    # Jinja2 web pages
    │   ├── static/       # CSS and browser JavaScript
    │   └── ...           # API, schemas, parser, graph, database and services
    ├── docs/             # Architecture, project report, demo and test plan
    ├── scripts/          # CLI and environment checks
    └── tests/            # API, graph, schema, tool and frontend tests
```

## Quick start

Commands below assume Python 3.10+ (the Docker image uses Python 3.12) and are run from the application directory.

### 1. Enter the application directory

```bash
cd tripmate-ai-complete
```

### 2. Create and activate a virtual environment

**Windows PowerShell**
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies and configure keys

```bash
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

Copy `.env.example` to `.env` and fill in the provider keys:

**Windows PowerShell**
```powershell
Copy-Item .env.example .env
```

**macOS / Linux**
```bash
cp .env.example .env
```

Required for a complete live planning request:
- `GROQ_API_KEY` - Groq model access.
- `AVIATIONSTACK_API_KEY` - flight schedule lookup.
- `TAVILY_API_KEY` - hotel web research.

PostgreSQL is optional for local development when `REQUIRE_DATABASE=false`. In that mode the app uses in-memory session state; sessions do not survive a process restart.

### 4. Start the application

```bash
uvicorn app.main:app --reload
```

Open:
- Web interface: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/docs
- Health endpoint: http://127.0.0.1:8000/health

### Docker Compose

From `tripmate-ai-complete/`, create and configure `.env`, then run:

```bash
docker compose up --build
```

The Compose configuration starts the app and PostgreSQL. Stop the services with `docker compose down`. To also remove the local database volume, use `docker compose down -v` (this deletes the stored database data).

## API overview

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Browser-based travel planner |
| GET | `/health` | Application and dependency status |
| POST | `/api/plan` | Create a plan or continue a session |
| GET | `/api/sessions/{thread_id}` | Retrieve a saved session |
| GET | `/docs` | Interactive OpenAPI documentation |

Example request:

```json
{
  "query": "Plan a 4-day trip from Delhi to Goa for 2 people, budget 50000 INR, with beaches and seafood."
}
```

Optional session continuation:

```json
{
  "query": "Make the trip 6 days and add a relaxed final day.",
  "thread_id": "my-goa-trip-001"
}
```

## CLI

Run from `tripmate-ai-complete/`:

```bash
python -m scripts.cli "4 days in Goa from Delhi for 2, 50000 INR, beaches and seafood"
python -m scripts.cli --thread my-trip-001 "make it 6 days"
python -m scripts.cli --interactive
```

## Testing

Run from `tripmate-ai-complete/`:

```bash
pytest
node tests/frontend/ui_smoke.js
```

The Python tests use a fake LLM and mocked HTTP calls, so the automated suite does not require provider API keys or live external services. The Node.js smoke test exercises the browser UI logic. These tests are not a substitute for a live end-to-end check with valid provider credentials.

## Documentation

- [Detailed application setup and usage](tripmate-ai-complete/README.md)
- [Requirements and system architecture](tripmate-ai-complete/docs/REQUIREMENTS_AND_ARCHITECTURE.md)
- [Project report](tripmate-ai-complete/docs/PROJECT_REPORT.md)
- [Test plan](tripmate-ai-complete/docs/TEST_PLAN.md)
- [Demo presentation script](tripmate-ai-complete/docs/DEMO_SCRIPT.md)
- [Submission checklist](tripmate-ai-complete/docs/SUBMISSION_CHECKLIST.md)

## Limitations and responsible use

1. AviationStack provides flight schedules/status, not guaranteed live ticket fares.
2. Hotel information is collected from web-search results; availability and displayed prices must be confirmed directly.
3. Budget values are estimates generated from available information, not quotations.
4. The application does not make reservations, accept payments, or provide travel-document/visa approval.
5. Provider quotas, API availability, and model availability can affect live results.
6. Authentication and production-grade rate limiting are not implemented. Do not expose an unrestricted instance publicly without adding appropriate access controls and request limits.
7. Do not commit real API keys, database passwords, or personal travel information.

## Project status

This repository contains the application source, documentation, Docker configuration, and automated test suite. Live provider behaviour and deployment should be verified in the target environment before making production-readiness claims.
