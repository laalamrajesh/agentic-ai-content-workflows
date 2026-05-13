"""Pytest configuration shared by all smoke tests.

Sets safe defaults in the environment **before** the platform's settings
module is imported, so tests can run without real cloud credentials.
"""

from __future__ import annotations

import os

# Disable Langfuse so @traced is a fast no-op everywhere.
os.environ.setdefault("LANGFUSE_ENABLED", "false")
os.environ.setdefault("LANGFUSE_PUBLIC_KEY", "")
os.environ.setdefault("LANGFUSE_SECRET_KEY", "")

# Use a dummy DB URL so importing modules that build engines doesn't fail.
os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://test:test@localhost:5432/test"
)
os.environ.setdefault("SQS_QUEUE_URL", "https://sqs.local/test")
os.environ.setdefault("APP_ENV", "local")
