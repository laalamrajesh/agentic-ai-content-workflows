"""MCQ answer key check artefact node."""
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


@traced(name="dsa_question_generation.mcq_answer_key_check", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "mcq_answer_key_check", {})
    arts = state.get("artefacts") or {}
    from workflows.dsa_question_generation.agents.agent_mcq_answer_key_check import resolve_agent_mcq_answer_key_check
    from workflows.dsa_question_generation.dspy.generators.mcq_answer_key_check_generator import McqAnswerKeyCheckGenerator
    agent = await resolve_agent_mcq_answer_key_check(ctx)
    composed = ctx.exec.build_llm_context(prompt=agent.prompt, skill_md=agent.skill)
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        pred = McqAnswerKeyCheckGenerator()(
            context=composed,
            mcq_md=str((arts.get("mcq") or {}).get("content_md", "")),
            mmcq_md=str((arts.get("mmcq") or {}).get("content_md", "")),
            description_md=str((arts.get("description") or {}).get("content_md", "")),
        )
    content_md = str(getattr(pred, "content_md", "") or "")
    structured = dict(getattr(pred, "structured", {}) or {})
    artefact = {
        "content_md": content_md,
        "produced_by": "mcq_answer_key_check_worker",
        "structured": structured,
    }
    patch = merge_artefacts(state, "mcq_answer_key_check", artefact)
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "mcq_answer_key_check", {"artefact_kind": "mcq_answer_key_check"})
    return patch
