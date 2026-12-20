"""Environment-driven settings (Task 1: environment configuration)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Groq
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    groq_temperature: float = 0.3
    structured_output_method: str = "function_calling"

    # AviationStack
    aviationstack_api_key: str = ""
    aviationstack_base_url: str = "http://api.aviationstack.com/v1"
    aviationstack_flight_date_filter: bool = False
    max_flights: int = 5

    # Tavily
    tavily_api_key: str = ""
    max_hotel_results: int = 6

    # PostgreSQL
    database_url: str = ""
    require_database: bool = False
    db_pool_size: int = 5
    db_connect_timeout: float = 5.0

    # App
    http_timeout_seconds: float = 15.0
    log_level: str = "INFO"

    @property
    def llm_configured(self) -> bool:
        return bool(self.groq_api_key.strip())

    @property
    def aviationstack_configured(self) -> bool:
        return bool(self.aviationstack_api_key.strip())

    @property
    def tavily_configured(self) -> bool:
        return bool(self.tavily_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
