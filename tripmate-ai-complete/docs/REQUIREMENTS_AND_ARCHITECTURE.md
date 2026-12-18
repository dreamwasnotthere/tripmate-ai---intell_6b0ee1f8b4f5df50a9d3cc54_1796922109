# TripMate AI: Requirements, Architecture and Environment

## 1. Problem and scope
Planning a trip means visiting many sites for flights, hotels, activities and costs, then merging the results by hand. TripMate AI takes one natural-language request and returns a structured plan: flights, hotel shortlist, day-by-day itinerary, estimated budget and recommendations.

**In scope:** natural-language input, flight lookup, hotel research, itinerary, budget estimate, session continuity, web UI, REST API, CLI, Docker.
**Out of scope:** booking or payment, user accounts, live fares, visa rules lookup, multi-currency conversion.

## 2. Requirements

### Functional
| ID | Requirement |
|---|---|
| F1 | Accept a free-text trip request (10 to 2000 characters). |
| F2 | Extract destination, origin, dates or length, travellers, budget, currency, interests and style. |
| F3 | Retrieve flights between origin and destination airports (AviationStack). |
| F4 | Research hotels for the destination and shortlist up to 4 (Tavily + LLM). |
| F5 | Generate an itinerary with exactly the requested number of days. |
| F6 | Produce a budget broken into six categories whose total always equals the sum of the lines. |
| F7 | Produce a summary, 4 to 6 recommendations and travel tips. |
| F8 | Save workflow state per `thread_id` in PostgreSQL; a later request in the same thread edits the earlier trip. |
| F9 | Provide a browser UI, a REST API and a CLI over the same service layer. |
| F10 | Report service status at `/health`. |

### Non-functional
| ID | Requirement |
|---|---|
| N1 | One failing external service (flights or hotels) must not fail the whole plan; the user sees a warning. |
| N2 | API keys never appear in responses, logs or error messages. |
| N3 | All user-visible text from the server is rendered with `textContent`, never `innerHTML`. |
| N4 | Invalid input returns 422 with a readable message; provider failures return 502. |
| N5 | The app runs with or without PostgreSQL (in-memory fallback, clearly reported) unless `REQUIRE_DATABASE=true`. |
| N6 | Cost figures are labelled as estimates (AI ethics: no false precision). |

## 3. Technology choices
| Concern | Choice | Reason |
|---|---|---|
| API and UI host | FastAPI + Jinja2 | Typed validation, OpenAPI docs, server-rendered shell |
| Validation | Pydantic v2 | One schema for API, LLM output and agent state |
| LLM | Groq via `langchain-groq` | Fast inference; structured output through LangChain |
| Orchestration | LangGraph | Parallel branches, shared state, built-in checkpointing |
| Flights | AviationStack REST | Required by brief; schedules and status |
| Hotels | Tavily search | Required by brief; fresh web results |
| Persistence | PostgreSQL + `langgraph-checkpoint-postgres` | Durable sessions |
| Packaging | Docker + Compose | One-command run with database |

## 4. Architecture

```mermaid
flowchart LR
  U[Browser or CLI] --> A[FastAPI]
  A --> P[Request parser<br/>Groq structured output]
  P --> G{{LangGraph}}
  G --> F[flight_agent<br/>AviationStack]
  G --> H[hotel_agent<br/>Tavily + Groq]
  F --> I[itinerary_agent<br/>Groq]
  H --> I
  I --> Z[final_agent<br/>Groq]
  Z --> A
  G <--> D[(PostgreSQL<br/>checkpoints by thread_id)]
```

### Agent responsibilities
| Agent | Reads from state | Writes to state | External calls | On failure |
|---|---|---|---|---|
| Request parser (pre-graph) | user text, previous request | `request` | Groq | 422 if no destination, 502 if model fails |
| `flight_agent` | `request` (IATA codes) | `flights`, `warnings` | AviationStack | empty list + warning |
| `hotel_agent` | `request` | `hotels`, `warnings` | Tavily, Groq | empty list or raw results + warning |
| `itinerary_agent` | `request`, `flights`, `hotels` | `itinerary`, `warnings` | Groq | 502 |
| `final_agent` | everything above | `final_plan` | Groq | 502 |

`flight_agent` and `hotel_agent` run in parallel; `itinerary_agent` starts when both finish.

### Shared state (`TripState`)
`request`, `flights`, `hotels`, `itinerary`, `final_plan`, `warnings` (custom reducer that resets each run), `history` (appended every run, so a thread remembers every message).

### Session continuity
Each request carries an optional `thread_id`. The service loads the last saved `request` for that thread and gives it to the parser as the previous trip, so "make it 6 days" edits the earlier plan instead of starting over. Inputs clear old outputs, so a failed run can never show a stale plan.

## 5. REST contract
`POST /api/plan` body `{ "query": str(10..2000), "thread_id": str(8..64, [A-Za-z0-9_-])? }` returns `TripResponse` (see `app/schemas.py`). `GET /api/sessions/{thread_id}` returns the saved response or 404. `GET /health` returns per-service status.

## 6. Environment configuration
1. Python 3.10+ (3.12 used in Docker).
2. `python -m venv .venv`, activate, `pip install -r requirements-dev.txt`.
3. `cp .env.example .env` and set `GROQ_API_KEY`, `AVIATIONSTACK_API_KEY`, `TAVILY_API_KEY`, `DATABASE_URL`.
4. Start PostgreSQL (see README) and run `python -m scripts.check_env --live`. It checks packages, keys, the database connection, and makes one small call to each API.

LangGraph creates its checkpoint tables on first start (`PostgresSaver.setup()`).

## 7. Risks and limitations
| Risk | Mitigation |
|---|---|
| LLM invents prices or places | Prompts forbid inventing, hotel prices only from search text, budget labelled as estimate, disclaimer on every plan |
| Prompt injection through user text or web snippets | Prompts mark both as data; outputs are schema-validated; UI escapes all text |
| Provider model retired | `GROQ_MODEL` is configurable (Groq retired `llama-3.3-70b-versatile` in Aug 2026) |
| AviationStack free plan is HTTP-only and has no fares | Documented; fare estimates come from the model |
| API quota exhaustion | Errors surface as warnings; one retry on LLM calls only |
| No authentication or rate limiting | Out of scope for the course project; put behind a gateway before public hosting |
