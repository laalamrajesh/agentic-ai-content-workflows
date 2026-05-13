"""UC-D: Pull document content from URL or payload stub."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="dsa_question_generation.uc_d_pull_doc", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "uc_d_pull_doc", {})
    payload = state.get("input_payload") or state.get("input") or {}
    url = str(payload.get("url") or "")
    raw_text = str(payload.get("text") or "")
    doc_content = raw_text
    if url and not raw_text:
        try:
            import httpx
            async with httpx.AsyncClient(timeout=30) as c:
                r = await c.get(url, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"})
                doc_content = r.text[:50000]
        except Exception:
            pass
    patch: dict[str, Any] = {"doc_raw_content": doc_content, "doc_source_url": url}
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "uc_d_pull_doc", {"content_length": len(doc_content)})
    return patch
