"""Groq LLM access through LangChain, with structured output and one retry."""

import logging
from functools import lru_cache
from typing import Any, TypeVar

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from app.config import get_settings
from app.errors import ConfigurationError, LLMError

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

_override: Any = None


def set_llm_override(llm: Any) -> None:
    """Replace the real model (used by tests). Pass None to restore."""
    global _override
    _override = llm


@lru_cache
def _build_llm(model: str, temperature: float, api_key: str, timeout: float):
    from langchain_groq import ChatGroq

    return ChatGroq(
        model=model,
        temperature=temperature,
        api_key=api_key,
        timeout=timeout,
        max_retries=2,
    )


def get_llm():
    if _override is not None:
        return _override
    settings = get_settings()
    if not settings.llm_configured:
        raise ConfigurationError(
            "The AI service is not configured yet: GROQ_API_KEY is missing on the server."
        )
    return _build_llm(
        settings.groq_model,
        settings.groq_temperature,
        settings.groq_api_key,
        max(settings.http_timeout_seconds * 4, 60.0),
    )


def structured_invoke(schema: type[T], system: str, human: str) -> T:
    """Ask the model for output matching `schema`. Retries once, then raises LLMError."""
    llm = get_llm()
    method = get_settings().structured_output_method
    runnable = llm.with_structured_output(schema, method=method)
    messages = [SystemMessage(content=system), HumanMessage(content=human)]

    last_error: Exception | None = None
    for attempt in (1, 2):
        try:
            result = runnable.invoke(messages)
            if result is None:
                raise ValueError("model returned no structured output")
            if isinstance(result, dict):
                result = schema.model_validate(result)
            return result
        except ConfigurationError:
            raise
        except Exception as exc:  # noqa: BLE001 - provider errors vary widely
            last_error = exc
            logger.warning(
                "LLM call for %s failed (attempt %d): %s",
                schema.__name__, attempt, type(exc).__name__,
            )
    raise LLMError(
        f"The AI model could not produce a valid {schema.__name__} "
        f"({type(last_error).__name__}). Try again in a moment."
    ) from last_error
