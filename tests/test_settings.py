"""Sanity check for settings parsing."""

from __future__ import annotations

from platform_core.shared.settings import settings


def test_settings_loaded() -> None:
    assert settings.APP_ENV == "local"
    assert settings.DATABASE_URL.startswith("postgresql+asyncpg://")
    # Langfuse is disabled in conftest.py via env var.
    assert settings.LANGFUSE_ENABLED is False or settings.LANGFUSE_PUBLIC_KEY == ""


def test_default_embedding_dimensions() -> None:
    assert settings.EMBEDDING_DIMENSIONS > 0
