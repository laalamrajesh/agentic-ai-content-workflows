"""Node 4: choose final output and run a custom tool to compute stats."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="workflow_one.finalize", kind=TraceKind.NODE)
async def node_finalize(
    state: dict[str, Any],
    *,
    ctx: ExecutionContext,
) -> dict[str, Any]:
    review = state.get("review") or {}
    final_text: str = review.get("revised") or state.get("draft") or ""

    # Use the workflow's custom registered tool to compute simple metrics.
    stats = await ctx.exec.invoke_tool("workflow_one.text_stats", text=final_text)

    output = {
        "final_text": final_text,
        "review_score": review.get("score"),
        "stats": stats,
    }

    new_trace = list(state.get("trace") or [])
    new_trace.append({"node": "finalize", "output_chars": len(final_text)})

    return {"output": output, "trace": new_trace}
