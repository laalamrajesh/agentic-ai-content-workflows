"""UC-D: Classify document segments into question types stub."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

import dspy

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="dsa_question_generation.uc_d_classifier", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "uc_d_classifier", {})
    segments = state.get("doc_segments") or []
    from workflows.dsa_question_generation.agents.agent_doc_classifier import resolve_agent_doc_classifier
    from workflows.dsa_question_generation.dspy.generators.doc_classify_generator import DocClassifyGenerator
    agent = await resolve_agent_doc_classifier(ctx)
    composed = ctx.exec.build_llm_context(prompt=agent.prompt, skill_md=agent.skill)
    classified: list[dict[str, Any]] = []
    for seg in segments[:20]:
        try:
            with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
                pred = DocClassifyGenerator()(
                    context=composed,
                    segment_text=str(seg.get("content", ""))[:2000],
                )
            structured = dict(getattr(pred, "structured", {}) or {})
            classified.append({**seg, "classification": structured})
        except Exception:
            classified.append({**seg, "classification": {}})
    patch: dict[str, Any] = {"doc_segments_classified": classified}
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "uc_d_classifier", {"classified_count": len(classified)})
    return patch
