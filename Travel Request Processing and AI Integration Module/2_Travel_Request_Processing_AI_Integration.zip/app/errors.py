"""Application exceptions. Each maps to one HTTP status in app.main."""


class TripMateError(Exception):
    """Base class for expected, user-reportable failures."""


class ConfigurationError(TripMateError):
    """A required API key or setting is missing."""


class RequestParseError(TripMateError):
    """The travel request could not be turned into a usable trip."""


class LLMError(TripMateError):
    """The language model failed or returned unusable output."""


class ExternalServiceError(TripMateError):
    """AviationStack or Tavily failed."""


class WorkflowError(TripMateError):
    """The agent workflow failed unexpectedly."""
