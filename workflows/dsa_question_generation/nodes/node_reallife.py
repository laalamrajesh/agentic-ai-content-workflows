"""Real-life context artefact node."""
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


def _summarize_plan(plan: dict[str, Any]) -> str:
    return (
        f"Problem: {plan.get('problem_name', '')}\n"
        f"Type: {plan.get('question_type', '')}\n"
        f"Level: {plan.get('scenario_level', '')}"
    )


@traced(name="dsa_question_generation.reallife", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "reallife", {})
    plan = state.get("plan") or {}
    arts = state.get("artefacts") or {}
    from workflows.dsa_question_generation.agents.agent_reallife import resolve_agent_reallife
    from workflows.dsa_question_generation.dspy.generators.reallife_generator import ReallifeGenerator
    agent = await resolve_agent_reallife(ctx)
    composed = ctx.exec.build_llm_context(prompt=agent.prompt, skill_md=agent.skill)
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        pred = ReallifeGenerator()(
            context=composed,
            description_md=str((arts.get("description") or {}).get("content_md", "")),
            plan_summary=_summarize_plan(plan),
        )
    content_md = str(getattr(pred, "content_md", "") or "")
    structured = dict(getattr(pred, "structured", {}) or {})
    artefact = {"content_md": content_md, "produced_by": "reallife_worker", "structured": structured}
    patch = merge_artefacts(state, "reallife", artefact)
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "reallife", {"artefact_kind": "reallife"})
    return patch
