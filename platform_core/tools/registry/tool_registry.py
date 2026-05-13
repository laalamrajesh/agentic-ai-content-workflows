"""Process-local tool registry.

Workflows register custom tools at import time using the
:func:`register_tool` decorator. The registry is module-global and shared
across the API and worker processes.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from platform_core.shared.exceptions import ToolNotFoundError

ToolFn = Callable[..., Awaitable[Any]]


@dataclass(slots=True)
class RegisteredTool:
    name: str
    func: ToolFn
    description: str = ""


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, RegisteredTool] = {}

    def register(self, name: str, func: ToolFn, *, description: str = "") -> None:
        if name in self._tools:
            # Re-registration is allowed (e.g. during tests / hot reload) but
            # we keep the call idempotent rather than raising.
            pass
        self._tools[name] = RegisteredTool(name=name, func=func, description=description)

    def get(self, name: str) -> RegisteredTool:
        if name not in self._tools:
            raise ToolNotFoundError(f"tool not registered: {name}")
        return self._tools[name]

    def names(self) -> list[str]:
        return sorted(self._tools.keys())


@lru_cache(maxsize=1)
def get_tool_registry() -> ToolRegistry:
    return ToolRegistry()


def register_tool(
    name: str, *, description: str = ""
) -> Callable[[ToolFn], ToolFn]:
    """Decorator for registering an async tool function at import time."""

    def decorator(func: ToolFn) -> ToolFn:
        get_tool_registry().register(name, func, description=description)
        return func

    return decorator
