"""UC-D: Digest classified document segments into a summary stub."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

import dspy

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="dsa_question_generation.uc_d_digest", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "uc_d_digest", {})
    classified = state.get("doc_segments_classified") or []
    combined_text = "\n\n".join(
        str(s.get("content", ""))[:500] for s in classified[:10]
    )
    from workflows.dsa_question_generation.agents.agent_doc_digest import resolve_agent_doc_digest
    from workflows.dsa_question_generation.dspy.generators.doc_digest_generator import DocDigestGenerator
    agent = await resolve_agent_doc_digest(ctx)
    composed = ctx.exec.build_llm_context(prompt=agent.prompt, skill_md=agent.skill)
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        pred = DocDigestGenerator()(
            context=composed,
            doc_content=combined_text[:8000],
        )
    content_md = str(getattr(pred, "content_md", "") or "")
    structured = dict(getattr(pred, "structured", {}) or {})
    patch: dict[str, Any] = {
        "doc_digest": {"content_md": content_md, "structured": structured},
    }
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "uc_d_digest", {})
    return patch
