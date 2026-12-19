"""Environment check (Task 1).  Run:  python -m scripts.check_env  [--live]

Verifies Python version, packages, API keys and the PostgreSQL connection.
--live also sends one tiny request to each external API.
"""

import importlib
import sys

PACKAGES = [
    "fastapi", "uvicorn", "jinja2", "pydantic", "pydantic_settings", "langgraph",
    "langchain_core", "langchain_groq", "psycopg", "psycopg_pool",
    "langgraph.checkpoint.postgres", "httpx",
]


def line(ok: bool, label: str, detail: str = "") -> bool:
    print(f"[{'PASS' if ok else 'FAIL'}] {label}{' - ' + detail if detail else ''}")
    return ok


def main() -> int:
    live = "--live" in sys.argv
    results = [line(sys.version_info >= (3, 10), "Python >= 3.10", sys.version.split()[0])]

    for name in PACKAGES:
        try:
            importlib.import_module(name)
            results.append(line(True, f"import {name}"))
        except Exception as exc:  # noqa: BLE001
            results.append(line(False, f"import {name}", f"{type(exc).__name__}: pip install -r requirements.txt"))

    from app.config import get_settings

    s = get_settings()
    results.append(line(s.llm_configured, "GROQ_API_KEY set", s.groq_model))
    results.append(line(s.aviationstack_configured, "AVIATIONSTACK_API_KEY set"))
    results.append(line(s.tavily_configured, "TAVILY_API_KEY set"))

    if not s.database_url:
        results.append(line(False, "DATABASE_URL set", "sessions will be in-memory only"))
    else:
        from app.db import create_checkpointer

        handle = create_checkpointer(s)
        ok, detail = handle.ping()
        results.append(line(handle.backend == "postgres" and ok, "PostgreSQL checkpointing", f"{handle.backend}: {detail}"))
        handle.close()

    if live:
        if s.llm_configured:
            try:
                from app.llm import get_llm

                reply = get_llm().invoke("Reply with the single word: ok")
                results.append(line(True, "Groq live call", str(reply.content)[:40]))
            except Exception as exc:  # noqa: BLE001
                results.append(line(False, "Groq live call", type(exc).__name__))
        if s.aviationstack_configured:
            try:
                from app.tools.aviationstack import fetch_flights

                flights = fetch_flights("DEL", "BOM", limit=1)
                results.append(line(True, "AviationStack live call", f"{len(flights)} flight(s)"))
            except Exception as exc:  # noqa: BLE001
                results.append(line(False, "AviationStack live call", str(exc)))
        if s.tavily_configured:
            try:
                from app.tools.tavily_hotels import search_hotel_web

                hits = search_hotel_web("hotels in Goa", max_results=1)
                results.append(line(True, "Tavily live call", f"{len(hits)} result(s)"))
            except Exception as exc:  # noqa: BLE001
                results.append(line(False, "Tavily live call", str(exc)))

    failed = results.count(False)
    print(f"\n{len(results) - failed}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
