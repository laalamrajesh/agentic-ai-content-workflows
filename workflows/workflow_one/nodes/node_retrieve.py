"""Node 1: retrieve relevant context from pgvector."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="workflow_one.retrieve", kind=TraceKind.NODE)
async def node_retrieve(
    state: dict[str, Any],
    *,
    ctx: ExecutionContext,
) -> dict[str, Any]:
    """Pull retrieval hits for the input ``topic`` and stash them on state."""

    topic: str = (state.get("input") or {}).get("topic", "").strip()
    hits = []
    if topic:
        hits = await ctx.exec.retrieve(topic, k=5)

    new_trace = list(state.get("trace") or [])
    new_trace.append(
        {
            "node": "retrieve",
            "topic": topic,
            "num_hits": len(hits),
        }
    )

    return {
        "retrieval_hits": hits,
        "trace": new_trace,
    }
