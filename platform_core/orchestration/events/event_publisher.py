"""Generic Redis pub/sub event fan-out.

No workflow-specific concepts live here. Any workflow can import this
class (via ctx.exec.emit_event) to broadcast progress events to the SSE
stream endpoint.
"""

from __future__ import annotations

import json
import time
from collections.abc import AsyncGenerator
from typing import Any

from platform_core.observability.logging.logger import get_logger

log = get_logger(__name__)


class EventPublisher:
    """Redis pub/sub fan-out keyed by run_id.

    Designed to be fail-open: any Redis error is swallowed so that a Redis
    outage never kills a workflow run.
    """

    def __init__(self, redis_client: Any | None = None) -> None:
        self._redis = redis_client

    @staticmethod
    def channel(run_id: str) -> str:
        return f"run:{run_id}:events"

    @property
    def enabled(self) -> bool:
        return self._redis is not None

    async def publish(self, run_id: str, event: dict[str, Any]) -> None:
        if not self._redis:
            return
        try:
            payload = json.dumps({"ts": time.time(), **event})
            await self._redis.publish(self.channel(run_id), payload)
        except Exception as exc:
            log.warning("event_publisher.publish_failed", run_id=run_id, error=str(exc))

    async def subscribe(self, run_id: str) -> AsyncGenerator[dict[str, Any], None]:
        if not self._redis:
            return
        pubsub = self._redis.pubsub()
        await pubsub.subscribe(self.channel(run_id))
        try:
            async for raw in pubsub.listen():
                if isinstance(raw, dict) and raw.get("type") == "message":
                    data = raw.get("data")
                    if isinstance(data, (str, bytes)):
                        try:
                            yield json.loads(data)
                        except (json.JSONDecodeError, TypeError):
                            pass
        finally:
            try:
                await pubsub.unsubscribe(self.channel(run_id))
                await pubsub.aclose()
            except Exception:
                pass


_default_publisher: EventPublisher | None = None


def get_event_publisher() -> EventPublisher:
    """Return the process-wide EventPublisher instance.

    Initialised lazily from settings.REDIS_URL. Falls back to a no-op
    publisher when Redis is not configured.
    """
    global _default_publisher
    if _default_publisher is None:
        from platform_core.shared.settings import settings
        if settings.REDIS_URL:
            try:
                import redis.asyncio as aioredis
                client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
                _default_publisher = EventPublisher(redis_client=client)
            except ImportError:
                log.warning("event_publisher.redis_not_installed")
                _default_publisher = EventPublisher()
        else:
            _default_publisher = EventPublisher()
    return _default_publisher
