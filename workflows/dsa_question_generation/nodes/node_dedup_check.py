"""Deduplication check node."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind
from platform_core.memory.dedup.duplicates import find_duplicates

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="dsa_question_generation.dedup_check", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "dedup_check", {})
    plan = state.get("plan") or {}
    title = str(plan.get("problem_name") or "Problem")
    excerpt = str(state.get("scraped_html_excerpt") or "")[:500]
    hits = await find_duplicates(
        ctx.exec.session,
        tenant_id=ctx.exec.tenant_id,
        workflow_name=ctx.exec.workflow_name,
        title=title,
        excerpt=excerpt,
    )
    await ctx.exec.emit_event("node.completed", "dedup_check", {"dedup_hit": len(hits) > 0})
    return {
        "dedup_hit": len(hits) > 0,
        "duplicate_question_ids": [h.question_ulid for h in hits[:5]],
    }
