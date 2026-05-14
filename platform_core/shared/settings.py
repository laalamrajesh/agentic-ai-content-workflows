"""Application settings loaded from environment variables / .env."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed configuration sourced from the process environment.

    All values come from ``.env`` (during local development) or from the
    runtime environment in deployed environments. No secret should ever be
    committed; see ``.env.example`` for the full set of supported keys.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # ------------------------------------------------------------------ app
    APP_ENV: Literal["local", "dev", "staging", "prod"] = "local"
    LOG_LEVEL: str = "INFO"

    # ------------------------------------------------------------- database
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/agentic",
        description="SQLAlchemy async URL (asyncpg driver).",
    )

    # ----------------------------------------------------------------- AWS
    AWS_REGION: str = "us-east-1"
    AWS_ACCESS_KEY_ID: str | None = None
    AWS_SECRET_ACCESS_KEY: str | None = None
    SQS_QUEUE_URL: str | None = None

    # ---------------------------------------------------------------- worker
    WORKER_CONCURRENCY: int = 4
    WORKER_VISIBILITY_TIMEOUT: int = 300
    WORKER_WAIT_TIME_SECONDS: int = 20
    WORKER_MAX_MESSAGES: int = 10

    # ------------------------------------------------------------------- s3
    S3_BUCKET: str | None = None

    # ---------------------------------------------------------------- redis
    REDIS_URL: str | None = None

    # ------------------------------------------------------------- langfuse
    LANGFUSE_PUBLIC_KEY: str | None = None
    LANGFUSE_SECRET_KEY: str | None = None
    LANGFUSE_HOST: str = "https://cloud.langfuse.com"
    LANGFUSE_ENABLED: bool = True
    # Falls back to APP_ENV when unset (see LangfuseTracer init).
    LANGFUSE_TRACING_ENVIRONMENT: str | None = None
    LANGFUSE_RELEASE: str | None = None
    LANGFUSE_DEBUG: bool = False
    LANGFUSE_SAMPLE_RATE: float = 1.0

    # -------------------------------------------------------------- litellm
    LITELLM_DEFAULT_MODEL: str = "openai/gpt-4o-mini"
    LITELLM_TIMEOUT_SECONDS: int = 60
    LITELLM_NUM_RETRIES: int = 2

    # ----------------------------------------------------------- embeddings
    EMBEDDING_MODEL: str = "openai/text-embedding-3-small"
    EMBEDDING_DIMENSIONS: int = 1536

    # ----------------------------------------------------------- langgraph
    LANGGRAPH_CHECKPOINTER: str = "memory"
    LANGGRAPH_CHECKPOINTER_DSN: str | None = None
    MAX_RETRIES: int = 3


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide :class:`Settings` instance.

    Cached so all callers share the same parsed config and so .env is read
    exactly once.
    """

    return Settings()


# Convenience module-level alias used throughout the codebase.
settings: Settings = get_settings()
