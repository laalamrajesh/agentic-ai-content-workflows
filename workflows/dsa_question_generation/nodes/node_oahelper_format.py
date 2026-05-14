"""OA Helper format artefact node."""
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


@traced(name="dsa_question_generation.oahelper_problem_json", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "oahelper_problem_json", {})
    arts = state.get("artefacts") or {}
    from workflows.dsa_question_generation.agents.agent_oahelper_format import resolve_agent_oahelper_format
    from workflows.dsa_question_generation.dspy.generators.oahelper_format_generator import OahelperFormatGenerator
    agent = await resolve_agent_oahelper_format(ctx)
    composed = ctx.exec.build_llm_context(prompt=agent.prompt, skill_md=agent.skill)
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        pred = OahelperFormatGenerator()(
            context=composed,
            description_md=str((arts.get("description") or {}).get("content_md", "")),
            solution_md=str((arts.get("solution") or {}).get("content_md", "")),
            vision_extracted_md=str((arts.get("vision_extracted") or {}).get("content_md", "")),
        )
    content_md = str(getattr(pred, "content_md", "") or "")
    structured = dict(getattr(pred, "structured", {}) or {})
    artefact = {
        "content_md": content_md,
        "produced_by": "oahelper_format_worker",
        "structured": structured,
    }
    patch = merge_artefacts(state, "oahelper_problem_json", artefact)
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "oahelper_problem_json", {"artefact_kind": "oahelper_problem_json"})
    return patch
