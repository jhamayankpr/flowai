from functools import lru_cache
from typing import List

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "FlowAI"
    log_level: str = "INFO"

    database_url: str
    database_url_sync: str

    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    nextauth_secret: str = Field(
        default="change-me-in-production",
        validation_alias=AliasChoices("NEXTAUTH_SECRET", "nextauth_secret"),
    )
    nextauth_issuer: str = Field(
        default="http://localhost:3000",
        validation_alias=AliasChoices("NEXTAUTH_URL", "nextauth_issuer"),
    )
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    anthropic_api_key: str = ""
    anthropic_model: str = "claude-opus-4-6"

    tavily_api_key: str = ""
    # Optional: OpenAI for 1536-d memory embeddings; memories save without it (embedding null).
    openai_api_key: str = ""

    flowai_encryption_key: str = Field(
        default="",
        validation_alias=AliasChoices("FLOWAI_ENCRYPTION_KEY", "flowai_encryption_key"),
    )

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    @field_validator("database_url", "database_url_sync")
    @classmethod
    def _strip_db(cls, v: str) -> str:
        return v.strip()

    @property
    def has_anthropic(self) -> bool:
        return bool(self.anthropic_api_key)

    @property
    def has_tavily(self) -> bool:
        return bool(self.tavily_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()


def refresh_settings() -> None:
    get_settings.cache_clear()
