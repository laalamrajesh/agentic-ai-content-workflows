"""LangGraph checkpointer factory.

Switches between an in-process MemorySaver (default / tests) and a
Postgres-backed PostgresSaver (production) via the
``LANGGRAPH_CHECKPOINTER`` env var.
"""

from __future__ import annotations

import os

from platform_core.observability.logging.logger import get_logger

log = get_logger(__name__)


def make_postgres_checkpointer():
    """Return a LangGraph checkpointer suitable for the current environment.

    ``LANGGRAPH_CHECKPOINTER=memory`` (default) → ``MemorySaver``
    ``LANGGRAPH_CHECKPOINTER=postgres``         → ``PostgresSaver``
    """
    from platform_core.shared.settings import settings

    backend = (settings.LANGGRAPH_CHECKPOINTER or "memory").lower()

    if backend == "postgres":
        try:
            from langgraph.checkpoint.postgres import PostgresSaver

            dsn = settings.LANGGRAPH_CHECKPOINTER_DSN or _async_to_sync_dsn(settings.DATABASE_URL)
            saver = PostgresSaver.from_conn_string(dsn)
            saver.setup()
            log.info("checkpointer.postgres", dsn=dsn[:40] + "...")
            return saver
        except Exception as exc:
            log.error("checkpointer.postgres_failed", error=str(exc))
            log.warning("checkpointer.fallback_memory")

    from langgraph.checkpoint.memory import MemorySaver

    log.info("checkpointer.memory")
    return MemorySaver()


def _async_to_sync_dsn(async_url: str) -> str:
    """Convert asyncpg DSN to psycopg2/psycopg3 sync DSN for PostgresSaver."""
    return (
        async_url.replace("postgresql+asyncpg://", "postgresql://")
        .replace("postgresql+psycopg2://", "postgresql://")
    )
