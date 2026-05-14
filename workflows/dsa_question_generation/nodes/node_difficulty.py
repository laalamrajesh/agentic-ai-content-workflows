"""Difficulty artefact node."""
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


@traced(name="dsa_question_generation.difficulty", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "difficulty", {})
    arts = state.get("artefacts") or {}
    from workflows.dsa_question_generation.agents.agent_difficulty import resolve_agent_difficulty
    from workflows.dsa_question_generation.dspy.generators.difficulty_generator import DifficultyGenerator
    agent = await resolve_agent_difficulty(ctx)
    composed = ctx.exec.build_llm_context(prompt=agent.prompt, skill_md=agent.skill)
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        pred = DifficultyGenerator()(
            context=composed,
            description_md=str((arts.get("description") or {}).get("content_md", "")),
            solution_md=str((arts.get("solution") or {}).get("content_md", "")),
        )
    content_md = str(getattr(pred, "content_md", "") or "")
    structured = dict(getattr(pred, "structured", {}) or {})
    artefact = {"content_md": content_md, "produced_by": "difficulty_worker", "structured": structured}
    patch = merge_artefacts(state, "difficulty", artefact)
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "difficulty", {"artefact_kind": "difficulty"})
    return patch
