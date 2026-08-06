"""
Application configuration.

All runtime configuration is sourced from environment variables (optionally
loaded from a `.env` file in local development) via `pydantic-settings`.
Nothing here is hardcoded, so the same codebase can run unmodified across
local, staging, and production environments by swapping environment
variables.

Usage:
    from app.config import get_settings

    settings = get_settings()
    settings.cors_origins  # -> ["http://localhost:3000", ...]

`get_settings()` is cached with `lru_cache` so the environment is parsed
once per process and the same `Settings` instance is reused everywhere
(including via FastAPI's dependency injection system).
"""

from functools import lru_cache
from typing import List, Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed, validated application settings."""

    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash"
    gemini_timeout_seconds: float = 30.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- General -----------------------------------------------------------
    app_name: str = Field(default="GEO Insight API")
    app_env: Literal["local", "development", "staging", "production"] = Field(
        default="local"
    )
    debug: bool = Field(default=True)
    api_v1_prefix: str = Field(default="/api/v1")

    # --- Server --------------------------------------------------------------
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)

    # --- CORS ----------------------------------------------------------------
    # Comma-separated list of allowed origins, e.g.:
    #   CORS_ORIGINS=http://localhost:3000,https://app.geoinsight.ai
    #
    # NOTE: stored internally as a raw string (`cors_origins_raw`) rather
    # than List[str] directly. pydantic-settings attempts to JSON-decode
    # env values for list-typed fields before validators run, which breaks
    # plain comma-separated input. Splitting is done ourselves via the
    # `cors_origins` property below instead.
    cors_origins_raw: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000",
        alias="CORS_ORIGINS",
    )

    # --- Logging ---------------------------------------------------------------
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO"
    )
    log_json: bool = Field(
        default=False,
        description="Emit structured JSON logs (recommended in production).",
    )

    # --- Future integrations (placeholders; unused for now) -------------------
    # Kept here so the settings surface is stable as features are added --
    # adding new env-backed config later won't require touching call sites.
    database_url: str | None = Field(default=None)
    openai_api_key: str | None = Field(default=None)
    anthropic_api_key: str | None = Field(default=None)

    # --- LLM analysis (Sprint 6: LLMAnalysisService, via Gemini) ----------------
    gemini_api_key: str | None = Field(
        default=None,
        description="Google Gemini API key. If unset, LLMAnalysisService is not "
        "constructed and audits fall back to a PARTIAL report with an "
        "explanatory LLMAnalysis.error instead of narrative sections.",
    )
    gemini_model: str = Field(
        default="gemini-2.0-flash",
        description="Gemini model name. Verify against current Gemini API "
        "documentation before relying on this default in production.",
    )
    gemini_timeout_seconds: float = Field(default=30.0)

    @property
    def cors_origins(self) -> List[str]:
        """Parsed list of allowed CORS origins."""
        return [
            origin.strip()
            for origin in self.cors_origins_raw.split(",")
            if origin.strip()
        ]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    """Return a cached, process-wide Settings instance."""
    return Settings()