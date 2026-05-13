"""Generic decorators reused across the platform.

Tracing-specific decorators live in
``platform_core.observability.tracing.trace_decorator``; this module is for
plumbing-level helpers (retry, async timing, etc.).
"""

from __future__ import annotations

import asyncio
import functools
import time
from collections.abc import Awaitable, Callable
from typing import Any, ParamSpec, TypeVar

from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

P = ParamSpec("P")
R = TypeVar("R")


def async_timed(
    label: str | None = None,
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
    """Log wall-clock duration for an async call. Useful in development.

    Production observability should use the Langfuse tracing decorator
    instead; this is a convenience for ad-hoc profiling.
    """

    def decorator(func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        name = label or f"{func.__module__}.{func.__qualname__}"

        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            start = time.perf_counter()
            try:
                return await func(*args, **kwargs)
            finally:
                elapsed_ms = (time.perf_counter() - start) * 1000
                # Local print kept intentionally lightweight; structured
                # logging is set up in observability/logging.
                print(f"[timed] {name} {elapsed_ms:.1f}ms")

        return wrapper

    return decorator


def with_retries(
    *,
    attempts: int = 3,
    initial_wait_s: float = 0.5,
    max_wait_s: float = 8.0,
    retry_on: tuple[type[BaseException], ...] = (Exception,),
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
    """Async retry decorator using exponential backoff.

    Wraps :class:`tenacity.AsyncRetrying` so workflows can opt into resilient
    network behavior with a single decorator.
    """

    def decorator(func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            retrying = AsyncRetrying(
                stop=stop_after_attempt(attempts),
                wait=wait_exponential(multiplier=initial_wait_s, max=max_wait_s),
                retry=retry_if_exception_type(retry_on),
                reraise=True,
            )
            async for attempt in retrying:
                with attempt:
                    return await func(*args, **kwargs)
            raise RuntimeError("unreachable: AsyncRetrying exited without yielding")

        return wrapper

    return decorator


def fire_and_forget(coro: Awaitable[Any]) -> asyncio.Task[Any]:
    """Schedule a coroutine without awaiting it. Errors are swallowed.

    Use sparingly; intended for best-effort side effects like flushing
    Langfuse spans on shutdown.
    """

    task: asyncio.Task[Any] = asyncio.create_task(coro)  # type: ignore[arg-type]

    def _done(t: asyncio.Task[Any]) -> None:
        if t.cancelled():
            return
        _ = t.exception()

    task.add_done_callback(_done)
    return task
