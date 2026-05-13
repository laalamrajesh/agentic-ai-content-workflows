"""Resolve and execute registered tools with timeouts and tracing."""

from __future__ import annotations

import asyncio
from typing import Any

from platform_core.shared.constants import DEFAULT_TOOL_TIMEOUT_SECONDS
from platform_core.tools.registry.tool_registry import (
    ToolRegistry,
    get_tool_registry,
)


class ToolExecutor:
    """Looks up tools by name and runs them with a per-call timeout."""

    def __init__(self, registry: ToolRegistry | None = None) -> None:
        self._registry = registry or get_tool_registry()

    async def invoke(
        self,
        name: str,
        *,
        timeout: int | None = None,
        **kwargs: Any,
    ) -> Any:
        tool = self._registry.get(name)
        coro = tool.func(**kwargs)
        return await asyncio.wait_for(
            coro,
            timeout=timeout or DEFAULT_TOOL_TIMEOUT_SECONDS,
        )
