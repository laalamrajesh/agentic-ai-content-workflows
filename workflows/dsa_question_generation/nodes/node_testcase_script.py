"""Test case script artefact node."""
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


@traced(name="dsa_question_generation.testcase_script", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "testcase_script", {})
    arts = state.get("artefacts") or {}
    from workflows.dsa_question_generation.agents.agent_testcase import resolve_agent_testcase
    from workflows.dsa_question_generation.dspy.generators.testcase_script_generator import TestcaseScriptGenerator
    agent = await resolve_agent_testcase(ctx)
    composed = ctx.exec.build_llm_context(prompt=agent.prompt, skill_md=agent.skill)
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        pred = TestcaseScriptGenerator()(
            context=composed,
            description_md=str((arts.get("description") or {}).get("content_md", "")),
            solution_md=str((arts.get("solution") or {}).get("content_md", "")),
            test_case_count=state.get("pipeline_config", {}).get("test_case_count", 30),
        )
    content_md = str(getattr(pred, "content_md", "") or "")
    structured = dict(getattr(pred, "structured", {}) or {})
    artefact = {"content_md": content_md, "produced_by": "testcase_worker", "structured": structured}
    patch = merge_artefacts(state, "testcase_script", artefact)
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "testcase_script", {"artefact_kind": "testcase_script"})
    return patch
