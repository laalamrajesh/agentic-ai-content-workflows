"""ContextVar-based graph-execution context.

Stores per-run values (publisher, run_id, last_node, checkpoint_fn) in
ContextVars so they are automatically isolated between concurrent
asyncio tasks (one task per SQS message).

Usage inside workflow_executor.py::

    tokens = set_graph_context(
        publisher=get_event_publisher(),
        run_id=str(execution_id),
        checkpoint_fn=...,
    )
    try:
        ...
    finally:
        reset_graph_context(tokens)
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from typing import Any

from platform_core.orchestration.events.event_publisher import EventPublisher

_publisher: ContextVar[EventPublisher | None] = ContextVar("publisher", default=None)
_run_id: ContextVar[str | None] = ContextVar("run_id", default=None)
_last_node: ContextVar[str | None] = ContextVar("last_node", default=None)
_checkpoint_fn: ContextVar[Callable[[dict], Awaitable[None]] | None] = ContextVar(
    "checkpoint_fn", default=None
)


def set_graph_context(
    *,
    publisher: EventPublisher,
    run_id: str,
    checkpoint_fn: Callable[[dict], Awaitable[None]] | None = None,
) -> tuple[Any, Any, Any, Any]:
    t1 = _publisher.set(publisher)
    t2 = _run_id.set(run_id)
    t3 = _last_node.set(None)
    t4 = _checkpoint_fn.set(checkpoint_fn)
    return t1, t2, t3, t4


def reset_graph_context(tokens: tuple[Any, Any, Any, Any]) -> None:
    t1, t2, t3, t4 = tokens
    _publisher.reset(t1)
    _run_id.reset(t2)
    _last_node.reset(t3)
    _checkpoint_fn.reset(t4)


def get_last_node() -> str | None:
    return _last_node.get()


async def emit_event(kind: str, node: str, payload: dict[str, Any] | None = None) -> None:
    """Publish a structured event for the SSE stream.

    Silently no-ops when called outside of a graph context (e.g. in tests
    that don't set up the context).
    """
    pub = _publisher.get()
    rid = _run_id.get()
    _last_node.set(node)
    if pub and rid:
        await pub.publish(rid, {"kind": kind, "node": node, "payload": payload or {}})


async def checkpoint_state(patch: dict[str, Any]) -> None:
    """Merge ``patch`` into the workflow_executions.state_blob via the stored callback."""
    fn = _checkpoint_fn.get()
    if fn:
        await fn(patch)
