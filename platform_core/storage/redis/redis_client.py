"""Optional Redis client.

Redis is not in the default ``requirements.txt`` because most workflows
won't need it. The client lazily imports ``redis.asyncio`` and degrades
gracefully when ``REDIS_URL`` is empty or the package is missing.

Use cases inside this platform are intentionally limited to:
  * Lightweight rate-limiting / dedupe at the API edge.
  * Per-tenant feature flags or hot config caches.

Workflows should *not* depend on Redis for correctness; PostgreSQL is the
source of truth.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from platform_core.shared.settings import settings


class RedisClient:
    """Thin async facade so callers don't import ``redis`` directly.

    When Redis is unavailable, every operation is a no-op or returns
    ``None`` so optional usage stays clean.
    """

    def __init__(self, url: str | None) -> None:
        self._url = url
        self._client: Any | None = None
        if url:
            try:
                import redis.asyncio as _redis  # type: ignore[import-untyped]

                self._client = _redis.from_url(url, decode_responses=True)
            except ImportError:
                # Package not installed; treat as disabled.
                self._client = None

    @property
    def enabled(self) -> bool:
        return self._client is not None

    async def get(self, key: str) -> str | None:
        if self._client is None:
            return None
        return await self._client.get(key)

    async def set(self, key: str, value: str, *, ex: int | None = None) -> None:
        if self._client is None:
            return
        await self._client.set(key, value, ex=ex)

    async def delete(self, key: str) -> None:
        if self._client is None:
            return
        await self._client.delete(key)

    async def close(self) -> None:
        if self._client is None:
            return
        await self._client.aclose()


@lru_cache(maxsize=1)
def get_redis_client() -> RedisClient:
    """Return a process-wide :class:`RedisClient`."""

    return RedisClient(settings.REDIS_URL)
