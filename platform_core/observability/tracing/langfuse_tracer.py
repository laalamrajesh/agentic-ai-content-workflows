"""Langfuse client singleton.

The platform always imports this module, but the underlying SDK is only
initialized when keys are configured. When disabled, the methods become
no-ops so workflows can keep their tracing decorators with no ``if``s.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from platform_core.shared.settings import settings


class LangfuseTracer:
    """Thin facade over the Langfuse SDK.

    Calls return ``None`` when tracing is disabled, so consumers can use
    the result as a context-style handle without checking for ``None``.
    """

    def __init__(self) -> None:
        self._client: Any | None = None
        self._enabled = bool(
            settings.LANGFUSE_ENABLED
            and settings.LANGFUSE_PUBLIC_KEY
            and settings.LANGFUSE_SECRET_KEY
        )
        if self._enabled:
            try:
                from langfuse import Langfuse  # type: ignore[import-not-found]

                self._client = Langfuse(
                    public_key=settings.LANGFUSE_PUBLIC_KEY,
                    secret_key=settings.LANGFUSE_SECRET_KEY,
                    host=settings.LANGFUSE_HOST,
                )
            except Exception:
                # Fail-open: a misconfigured tracer must never break workflows.
                self._client = None
                self._enabled = False

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def client(self) -> Any | None:
        return self._client

    def trace(
        self,
        *,
        name: str,
        user_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        tags: list[str] | None = None,
    ) -> Any | None:
        if not self._enabled or self._client is None:
            return None
        return self._client.trace(
            name=name,
            user_id=user_id,
            metadata=metadata or {},
            tags=tags or [],
        )

    def flush(self) -> None:
        if self._client is not None:
            try:
                self._client.flush()
            except Exception:
                pass


@lru_cache(maxsize=1)
def get_langfuse_tracer() -> LangfuseTracer:
    return LangfuseTracer()
