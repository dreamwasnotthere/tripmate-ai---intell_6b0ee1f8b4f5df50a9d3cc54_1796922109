"""FastAPI application: REST API + browser UI (Tasks 2 and 4)."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path as FsPath

from fastapi import FastAPI, HTTPException, Path, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import __version__
from app.config import Settings, get_settings
from app.db import create_checkpointer, memory_handle
from app.errors import (
    ConfigurationError,
    ExternalServiceError,
    LLMError,
    RequestParseError,
    WorkflowError,
)
from app.graph import build_graph
from app.schemas import THREAD_ID_PATTERN, TripRequest, TripResponse
from app.service import build_response, get_session_values, plan_trip

BASE_DIR = FsPath(__file__).resolve().parent

EXAMPLES = [
    "Plan a 4-day trip from Delhi to Goa for 2 people, budget 50,000 INR, we love beaches and seafood.",
    "5 days in Paris from London in May for a couple. Museums, food and a relaxed pace. Budget 2,500 EUR.",
    "Weekend in Tokyo from Bengaluru, solo, mid-range hotels, anime, ramen and temples.",
]


def create_app(settings: Settings | None = None, graph=None, handle=None) -> FastAPI:
    """Build the app. Pass `graph` to inject a prebuilt workflow (used by tests)."""
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        logging.basicConfig(
            level=settings.log_level.upper(),
            format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        )
        if graph is None:
            real_handle = create_checkpointer(settings)
            app.state.handle = real_handle
            app.state.graph = build_graph(real_handle.saver)
            try:
                yield
            finally:
                real_handle.close()
        else:
            app.state.handle = handle or memory_handle("in-memory (injected)")
            app.state.graph = graph
            yield

    app = FastAPI(
        title="TripMate AI",
        version=__version__,
        description="Multi-agent travel planning API.",
        lifespan=lifespan,
    )
    app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
    templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

    # ---------------------------------------------------------------- errors
    def _json(status: int, code: str, message: str) -> JSONResponse:
        return JSONResponse(status_code=status, content={"error": code, "detail": message})

    @app.exception_handler(RequestParseError)
    async def _parse(_: Request, exc: RequestParseError):
        return _json(422, "request_not_understood", str(exc))

    @app.exception_handler(ConfigurationError)
    async def _config(_: Request, exc: ConfigurationError):
        return _json(503, "not_configured", str(exc))

    @app.exception_handler(LLMError)
    async def _llm(_: Request, exc: LLMError):
        return _json(502, "llm_error", str(exc))

    @app.exception_handler(ExternalServiceError)
    async def _external(_: Request, exc: ExternalServiceError):
        return _json(502, "external_service_error", str(exc))

    @app.exception_handler(WorkflowError)
    async def _workflow(_: Request, exc: WorkflowError):
        return _json(500, "workflow_error", str(exc))

    # ----------------------------------------------------------------- pages
    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def index(request: Request):
        return templates.TemplateResponse(
            request, "index.html", {"examples": EXAMPLES, "version": __version__}
        )

    # ------------------------------------------------------------------- API
    @app.get("/health")
    def health(request: Request):
        db_ok, db_detail = request.app.state.handle.ping()
        backend = request.app.state.handle.backend
        services = {
            "llm": {"configured": settings.llm_configured, "model": settings.groq_model},
            "aviationstack": {"configured": settings.aviationstack_configured},
            "tavily": {"configured": settings.tavily_configured},
            "database": {"backend": backend, "ok": db_ok, "detail": db_detail},
        }
        degraded = (
            not settings.llm_configured
            or not settings.aviationstack_configured
            or not settings.tavily_configured
            or backend != "postgres"
            or not db_ok
        )
        return {
            "status": "degraded" if degraded else "ok",
            "version": __version__,
            "services": services,
        }

    @app.post("/api/plan", response_model=TripResponse)
    def create_plan(body: TripRequest, request: Request):
        return plan_trip(request.app.state.graph, body.query, body.thread_id)

    @app.get("/api/sessions/{thread_id}", response_model=TripResponse)
    def get_session(request: Request, thread_id: str = Path(..., pattern=THREAD_ID_PATTERN)):
        values = get_session_values(request.app.state.graph, thread_id)
        if not values.get("final_plan"):
            raise HTTPException(status_code=404, detail="No saved trip plan for that session ID.")
        return build_response(thread_id, values)

    return app


app = create_app()
