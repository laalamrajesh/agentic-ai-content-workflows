"""Editorial extension stub: orchestrates editorial planner + solution + persist."""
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


@traced(name="dsa_question_generation.editorial_extension", kind=TraceKind.NODE)
async def run_editorial(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "editorial_extension", {})
    arts = state.get("artefacts") or {}
    description_md = str((arts.get("description") or {}).get("content_md", ""))
    solution_md = str((arts.get("solution") or {}).get("content_md", ""))

    from workflows.dsa_question_generation.agents.agent_editorial_planner import resolve_agent_editorial_planner
    from workflows.dsa_question_generation.agents.agent_editorial_solution import resolve_agent_editorial_solution
    from workflows.dsa_question_generation.dspy.generators.editorial_planner_generator import EditorialPlannerGenerator
    from workflows.dsa_question_generation.dspy.generators.editorial_solution_generator import EditorialSolutionGenerator

    ep_agent = await resolve_agent_editorial_planner(ctx)
    ep_composed = ctx.exec.build_llm_context(prompt=ep_agent.prompt, skill_md=ep_agent.skill)
    with dspy.context(lm=ctx.exec.make_dspy_lm(ep_agent.model_config)):
        ep_pred = EditorialPlannerGenerator()(
            context=ep_composed,
            description_md=description_md,
            solution_md=solution_md,
        )
    editorial_plan_md = str(getattr(ep_pred, "content_md", "") or "")
    state = merge_artefacts(state, "editorial_plan", {
        "content_md": editorial_plan_md,
        "produced_by": "editorial_planner",
        "structured": dict(getattr(ep_pred, "structured", {}) or {}),
    })

    es_agent = await resolve_agent_editorial_solution(ctx)
    es_composed = ctx.exec.build_llm_context(prompt=es_agent.prompt, skill_md=es_agent.skill)
    with dspy.context(lm=ctx.exec.make_dspy_lm(es_agent.model_config)):
        es_pred = EditorialSolutionGenerator()(
            context=es_composed,
            description_md=description_md,
            editorial_plan_md=editorial_plan_md,
        )
    editorial_solution_md = str(getattr(es_pred, "content_md", "") or "")
    patch = merge_artefacts(state, "editorial_solution", {
        "content_md": editorial_solution_md,
        "produced_by": "editorial_solution_worker",
        "structured": dict(getattr(es_pred, "structured", {}) or {}),
    })
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "editorial_extension", {})
    return patch
