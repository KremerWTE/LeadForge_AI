"""
LeadForge Configuration
Loads settings from environment variables with sensible defaults.
"""
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Application
    app_name: str = "LeadForge"
    debug: bool = False
    secret_key: str = "change-me-in-production"

    # Database
    database_url: str = "postgresql+asyncpg://leadforge:leadforge@localhost:5432/leadforge"
    database_pool_size: int = 5
    database_max_overflow: int = 10

    # Redis (for job queue)
    redis_url: str = "redis://localhost:6379/0"

    # LLM Configuration
    llm_provider: Literal["openai", "anthropic", "local"] = "openai"
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    llm_model: str = "gpt-4-turbo-preview"
    llm_max_tokens: int = 2000
    llm_temperature: float = 0.7

    # Frontend URLs
    frontend_url: str = "http://localhost:3000"
    public_site_url: str = "http://localhost:3000"

    # API Settings
    api_v1_prefix: str = "/api/v1"

    # Scoring Model
    scoring_model_version: str = "v1.0"

    # Page Generation
    page_prompt_version: str = "v1.0"

    @property
    def sync_database_url(self) -> str:
        """Return synchronous database URL for Alembic migrations."""
        return self.database_url.replace("+asyncpg", "")


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
