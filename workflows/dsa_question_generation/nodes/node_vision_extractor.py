"""Vision extractor artefact node."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

import dspy

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


def merge_artefacts(state: dict[str, Any], kind: str, artefact: dict[str, Any]) -> dict[str, Any]:
    arts = dict(state.get("artefacts") or {})
    arts[kind] = artefact
    return {"artefacts": arts}


@traced(name="dsa_question_generation.vision_extracted", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "vision_extracted", {})
    payload = state.get("input_payload") or state.get("input") or {}
    from workflows.dsa_question_generation.agents.agent_vision_extractor import resolve_agent_vision_extractor
    from workflows.dsa_question_generation.dspy.generators.vision_extracted_generator import VisionExtractedGenerator
    agent = await resolve_agent_vision_extractor(ctx)
    composed = ctx.exec.build_llm_context(prompt=agent.prompt, skill_md=agent.skill)
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        pred = VisionExtractedGenerator()(
            context=composed,
            image_url=str(payload.get("url") or ""),
            raw_text=str(payload.get("text") or ""),
        )
    content_md = str(getattr(pred, "content_md", "") or "")
    structured = dict(getattr(pred, "structured", {}) or {})
    artefact = {"content_md": content_md, "produced_by": "vision_worker", "structured": structured}
    patch = merge_artefacts(state, "vision_extracted", artefact)
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "vision_extracted", {"artefact_kind": "vision_extracted"})
    return patch
