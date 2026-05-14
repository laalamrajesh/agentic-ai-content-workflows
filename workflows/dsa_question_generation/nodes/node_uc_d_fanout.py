"""UC-D: Fan out document segments into individual generation tasks stub."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="dsa_question_generation.uc_d_fanout", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "uc_d_fanout", {})
    classified = state.get("doc_segments_classified") or []
    tasks: list[dict[str, Any]] = []
    for seg in classified:
        classification = seg.get("classification") or {}
        q_type = classification.get("question_type", "standard")
        if q_type not in ("skip", "ignore"):
            tasks.append({
                "segment_content": seg.get("content", ""),
                "question_type": q_type,
                "classification": classification,
            })
    patch: dict[str, Any] = {
        "doc_fanout_tasks": tasks,
        "doc_fanout_total": len(tasks),
    }
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "uc_d_fanout", {"task_count": len(tasks)})
    return patch
