"""Platform X format artefact node."""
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


@traced(name="dsa_question_generation.platform_x_problem_md", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "platform_x_problem_md", {})
    arts = state.get("artefacts") or {}
    from workflows.dsa_question_generation.agents.agent_platform_x_format import resolve_agent_platform_x_format
    from workflows.dsa_question_generation.dspy.generators.platform_x_format_generator import PlatformXFormatGenerator
    agent = await resolve_agent_platform_x_format(ctx)
    composed = ctx.exec.build_llm_context(prompt=agent.prompt, skill_md=agent.skill)
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        pred = PlatformXFormatGenerator()(
            context=composed,
            description_md=str((arts.get("description") or {}).get("content_md", "")),
            solution_md=str((arts.get("solution") or {}).get("content_md", "")),
            hints_md=str((arts.get("hints") or {}).get("content_md", "")),
            titles_md=str((arts.get("titles") or {}).get("content_md", "")),
        )
    content_md = str(getattr(pred, "content_md", "") or "")
    structured = dict(getattr(pred, "structured", {}) or {})
    artefact = {
        "content_md": content_md,
        "produced_by": "platform_x_format_worker",
        "structured": structured,
    }
    patch = merge_artefacts(state, "platform_x_problem_md", artefact)
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "platform_x_problem_md", {"artefact_kind": "platform_x_problem_md"})
    return patch
