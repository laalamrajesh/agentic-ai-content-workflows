"""Tests for EventPublisher Redis pub/sub."""
from __future__ import annotations
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestEventPublisher:
    @pytest.fixture
    def publisher_no_redis(self):
        """Publisher with Redis disabled."""
        with patch.dict("os.environ", {"REDIS_URL": ""}):
            from platform_core.orchestration.events.event_publisher import EventPublisher
            p = EventPublisher(redis_url=None)
        return p

    def test_channel_name(self, publisher_no_redis):
        ch = publisher_no_redis.channel("run-123")
        assert "run-123" in ch

    def test_enabled_false_without_redis(self, publisher_no_redis):
        assert publisher_no_redis.enabled is False

    @pytest.mark.asyncio
    async def test_publish_noop_when_disabled(self, publisher_no_redis):
        # Should not raise even with no Redis
        await publisher_no_redis.publish("run-123", {"kind": "test", "data": {}})
