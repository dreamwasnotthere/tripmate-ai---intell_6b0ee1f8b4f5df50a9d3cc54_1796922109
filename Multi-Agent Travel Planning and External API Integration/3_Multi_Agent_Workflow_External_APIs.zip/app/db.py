"""PostgreSQL connectivity and LangGraph checkpointing (Tasks 1 and 3)."""

import logging
from dataclasses import dataclass, field
from typing import Any

from app.config import Settings
from app.errors import ConfigurationError

logger = logging.getLogger(__name__)


def memory_saver():
    try:
        from langgraph.checkpoint.memory import InMemorySaver as Saver
    except ImportError:  # older langgraph
        from langgraph.checkpoint.memory import MemorySaver as Saver
    return Saver()


@dataclass
class CheckpointerHandle:
    saver: Any
    backend: str  # "postgres" or "memory"
    detail: str = ""
    pool: Any = field(default=None, repr=False)

    def ping(self) -> tuple[bool, str]:
        if self.backend != "postgres":
            return True, self.detail
        try:
            with self.pool.connection() as conn:
                conn.execute("SELECT 1")
            return True, "connected"
        except Exception as exc:  # noqa: BLE001
            return False, f"unreachable ({type(exc).__name__})"

    def close(self) -> None:
        if self.pool is not None:
            try:
                self.pool.close()
            except Exception:  # noqa: BLE001
                logger.debug("pool close failed", exc_info=True)


def memory_handle(detail: str) -> CheckpointerHandle:
    return CheckpointerHandle(saver=memory_saver(), backend="memory", detail=detail)


def create_checkpointer(settings: Settings) -> CheckpointerHandle:
    """Connect to PostgreSQL and create the checkpoint tables.

    Falls back to in-memory sessions unless REQUIRE_DATABASE=true.
    """
    if not settings.database_url.strip():
        if settings.require_database:
            raise ConfigurationError("DATABASE_URL is required but not set.")
        return memory_handle("DATABASE_URL not set; sessions are kept in memory only")

    pool = None
    try:
        from langgraph.checkpoint.postgres import PostgresSaver
        from psycopg.rows import dict_row
        from psycopg_pool import ConnectionPool

        pool = ConnectionPool(
            conninfo=settings.database_url,
            min_size=1,
            max_size=settings.db_pool_size,
            timeout=settings.db_connect_timeout,
            kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
            open=False,
        )
        pool.open(wait=True, timeout=settings.db_connect_timeout)
        saver = PostgresSaver(pool)
        saver.setup()  # creates checkpoint tables if missing
        logger.info("PostgreSQL checkpointing enabled")
        return CheckpointerHandle(saver=saver, backend="postgres", detail="connected", pool=pool)
    except Exception as exc:  # noqa: BLE001
        if pool is not None:
            try:
                pool.close()
            except Exception:  # noqa: BLE001
                pass
        if settings.require_database:
            raise ConfigurationError(
                f"PostgreSQL is required but unreachable ({type(exc).__name__})."
            ) from exc
        logger.warning("PostgreSQL unavailable (%s); using in-memory sessions", type(exc).__name__)
        return memory_handle(
            f"PostgreSQL unavailable ({type(exc).__name__}); sessions are kept in memory only"
        )
