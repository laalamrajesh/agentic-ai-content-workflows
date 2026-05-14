"""UC-EDITORIAL: Plan the editorial structure stub."""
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


@traced(name="dsa_question_generation.editorial_planner", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "editorial_planner", {})
    arts = state.get("artefacts") or {}
    description_md = str((arts.get("description") or {}).get("content_md", ""))
    solution_md = str((arts.get("solution") or {}).get("content_md", ""))
    from workflows.dsa_question_generation.agents.agent_editorial_planner import resolve_agent_editorial_planner
    from workflows.dsa_question_generation.dspy.generators.editorial_planner_generator import EditorialPlannerGenerator
    agent = await resolve_agent_editorial_planner(ctx)
    composed = ctx.exec.build_llm_context(prompt=agent.prompt, skill_md=agent.skill)
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        pred = EditorialPlannerGenerator()(
            context=composed,
            description_md=description_md,
            solution_md=solution_md,
        )
    content_md = str(getattr(pred, "content_md", "") or "")
    structured = dict(getattr(pred, "structured", {}) or {})
    artefact = {"content_md": content_md, "produced_by": "editorial_planner", "structured": structured}
    patch = merge_artefacts(state, "editorial_plan", artefact)
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "editorial_planner", {"artefact_kind": "editorial_plan"})
    return patch
