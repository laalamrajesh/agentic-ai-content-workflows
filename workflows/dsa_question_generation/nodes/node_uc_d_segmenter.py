"""UC-D: Segment a document into logical sections stub."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

import dspy

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="dsa_question_generation.uc_d_segmenter", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "uc_d_segmenter", {})
    doc_raw_content = str(state.get("doc_raw_content") or "")
    from workflows.dsa_question_generation.agents.agent_doc_segmenter import resolve_agent_doc_segmenter
    from workflows.dsa_question_generation.dspy.generators.doc_segments_generator import DocSegmentsGenerator
    agent = await resolve_agent_doc_segmenter(ctx)
    composed = ctx.exec.build_llm_context(prompt=agent.prompt, skill_md=agent.skill)
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        pred = DocSegmentsGenerator()(
            context=composed,
            doc_content=doc_raw_content[:12000],
        )
    structured = dict(getattr(pred, "structured", {}) or {})
    segments: list[dict[str, Any]] = structured.get("segments", [])
    patch: dict[str, Any] = {"doc_segments": segments}
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "uc_d_segmenter", {"segment_count": len(segments)})
    return patch
