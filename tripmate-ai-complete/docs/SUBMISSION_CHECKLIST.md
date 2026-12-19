# Submission and Demonstration Checklist

Use this checklist before submitting or demonstrating TripMate AI.

## Repository

- [ ] Root README describes the project and links to the detailed documentation.
- [ ] Application source is inside `tripmate-ai-complete/`.
- [ ] `.env.example` contains placeholders only.
- [ ] Real `.env` files and API keys are not committed.
- [ ] Project report, architecture, test plan, and demo script are present.

## Local setup

- [ ] Python 3.10+ is installed (Python 3.12 is used in Docker).
- [ ] Dependencies install from `requirements-dev.txt`.
- [ ] A local `.env` file has been created from `.env.example`.
- [ ] Required provider keys have been entered privately for a live demo.
- [ ] PostgreSQL is running if durable session persistence is being demonstrated.

## Verification

Run from `tripmate-ai-complete/`:

```bash
python -m pytest -q
node tests/frontend/ui_smoke.js
```

- [ ] Record the actual test output; do not claim tests passed unless they were run.
- [ ] Open the web interface at `http://127.0.0.1:8000`.
- [ ] Check `/health` and understand any degraded service status.
- [ ] Submit one realistic travel request with a valid destination and origin.
- [ ] Confirm that warnings are visible when an external service is unavailable.
- [ ] Reuse a session ID to demonstrate trip continuation if PostgreSQL is configured.
- [ ] Check the itinerary, budget, recommendations, and disclaimer.
- [ ] Verify flight and hotel details directly with providers; they are not bookings.

## Docker (if required for the demonstration)

- [ ] Create and configure `.env` before starting Compose.
- [ ] Run `docker compose up --build` from the application directory.
- [ ] Confirm the app and database containers become healthy.
- [ ] Stop with `docker compose down`; use `-v` only if intentionally deleting local database data.

## Presentation points

- [ ] Explain the problem and project objectives.
- [ ] Show the architecture and the four agent responsibilities.
- [ ] Explain why flight and hotel research can run in parallel.
- [ ] Demonstrate the browser interface and a sample request.
- [ ] Explain session continuation and persistence.
- [ ] Mention testing with mocked services.
- [ ] State limitations honestly: no booking, no guaranteed fares, and estimated budgets.

## Final security check

- [ ] No API keys, passwords, private tokens, or personal user data are visible in the repository.
- [ ] Do not paste secrets into screenshots, reports, or presentation slides.
- [ ] Do not expose an unrestricted public API instance without authentication and rate limiting.
