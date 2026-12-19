# TripMate AI: Test Plan and Record

Run automated tests: `pytest` (no API keys needed; uses a fake LLM and mocked HTTP).
Run the environment check: `python -m scripts.check_env --live`.

## A. Automated tests
| Area | File | What it proves |
|---|---|---|
| Input validation | `tests/test_schemas.py` | length limits, whitespace, thread ID format, date logic, IATA cleaning, traveller limits |
| External APIs | `tests/test_tools.py` | normalisation, limits, error payloads, HTTP and network errors, invalid JSON, missing keys, **API key never leaks** |
| Multi-agent workflow | `tests/test_graph.py` | all four agents run, budget total recomputed, over-budget flag, thread continuity and isolation, graceful degradation, no stale warnings |
| REST API and UI shell | `tests/test_api.py` | health, page controls present, static files, full plan, 422/502/404 paths, session round trip |

| Browser UI logic | `tests/frontend/ui_smoke.js` | Run with `node tests/frontend/ui_smoke.js` (Node 18+, no install). Loads the real `app.js` against a simulated page and clicks every control: example chips, Plan, Copy ID, Download, Print, Load session, New trip; checks error messages and that server text can never inject HTML |

## B. Manual end-to-end checklist (browser)
Mark each row Pass or Fail with your real keys and PostgreSQL running.

| # | Step | Expected | Result |
|---|---|---|---|
| 1 | Open `/` | Page loads; header pills show service status | |
| 2 | Click each example chip | Text area fills; counter updates | |
| 3 | Click **Plan my trip** with empty box | Inline error, no request sent | |
| 4 | Submit "hi" | Error: at least 10 characters | |
| 5 | Submit a valid trip | Spinner, then flights, hotels, itinerary, budget, recommendations | |
| 6 | Check budget | Total equals sum of the six lines | |
| 7 | Click **Copy ID** | Button shows "Copied" | |
| 8 | Submit "make it 2 days longer" | Same session ID; itinerary length changes | |
| 9 | Refresh the page | Last plan reloads from the saved session | |
| 10 | Paste an ID into **Continue an earlier session**, click **Load** | Plan loads | |
| 11 | Load a made-up valid ID | Error: no saved trip plan | |
| 12 | Click **Download JSON** | File downloads and opens | |
| 13 | Click **Print** | Print preview shows only the plan | |
| 14 | Click **New trip** | Form and results cleared; session shows "new trip" | |
| 15 | Submit "I want to go somewhere nice" | Friendly message asking for a destination | |
| 16 | Remove `AVIATIONSTACK_API_KEY`, restart, plan | Plan still works; flights warning shown | |
| 17 | Remove `TAVILY_API_KEY`, restart, plan | Plan still works; hotels warning shown | |
| 18 | Stop PostgreSQL, restart app | Pill says "Sessions in memory" | |
| 19 | `docker compose up --build` | App healthy; pill says "PostgreSQL saved" | |
| 20 | Restart the app container, reload a saved session | Plan still loads (durable checkpoint) | |
| 21 | Phone-width window (about 375 px) | Layout stacks; table scrolls sideways | |

## C. CLI checks
| Command | Expected |
|---|---|
| `python -m scripts.cli "4 days in Goa from Delhi for 2"` | Formatted plan printed |
| `python -m scripts.cli --thread abc12345 "make it 6 days"` | Continues that thread |
| `python -m scripts.cli --json "..."` | Valid JSON |
| `python -m scripts.cli` | Usage error, exit code 2 |

## D. Execution record (fill in before submitting)
| Date | Tester | `pytest` result | Manual checklist | Notes |
|---|---|---|---|---|
| | | | /21 | |
