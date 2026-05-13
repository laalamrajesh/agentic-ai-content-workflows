"""Solution artefact node."""
from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

import dspy

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind
from platform_core.memory.retrieval.domain_retrieval import similar_artefacts, rubric_history
from workflows.dsa_question_generation.agents.agent_solution import resolve_agent_solution
from workflows.dsa_question_generation.dspy.generators.solution_generator import SolutionGenerator

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext

_FENCE = re.compile(r"^```(?:python|py)?\s*\n?(?P<body>.*?)\n?```\s*$", re.DOTALL)


def _strip_fence(text: str) -> str:
    m = _FENCE.match((text or "").strip())
    return m.group("body").strip() if m else (text or "").strip()


def merge_artefacts(state: dict[str, Any], kind: str, artefact: dict[str, Any]) -> dict[str, Any]:
    arts = dict(state.get("artefacts") or {})
    arts[kind] = artefact
    return {"artefacts": arts}


@traced(name="dsa_question_generation.solution", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "solution", {})
    plan = state.get("plan") or {}
    desc_art = (state.get("artefacts") or {}).get("description") or {}
    description_md = str(desc_art.get("content_md", ""))
    if not description_md.strip():
        await ctx.exec.emit_event("node.completed", "solution", {"note": "no_description"})
        return {}
    rhist = await rubric_history(
        ctx.exec.session,
        tenant_id=ctx.exec.tenant_id,
        workflow_name=ctx.exec.workflow_name,
        node_name="solution",
        limit=10,
    )
    hits = await similar_artefacts(
        ctx.exec.session,
        tenant_id=ctx.exec.tenant_id,
        workflow_name=ctx.exec.workflow_name,
        artefact_kind="solution",
        query=description_md[:500],
        k=2,
    )
    agent = await resolve_agent_solution(ctx)
    composed = ctx.exec.build_llm_context(prompt=agent.prompt, skill_md=agent.skill)
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        pred = SolutionGenerator()(
            context=composed,
            plan_summary=f"Problem: {plan.get('problem_name', '')}\nType: {plan.get('question_type', '')}",
            description_md=description_md[:8000],
            retry_hint=(state.get("retry_rubric_hints") or {}).get("solution", ""),
            reviewer_feedback="",
            rubric_history="\n".join(
                f"[{h.get('verdict', '?')}] {h.get('content_md', '')[:200]}" for h in rhist
            ),
            market_examples="",
        )
    content_md = _strip_fence(str(getattr(pred, "content_md", "") or ""))
    structured = dict(getattr(pred, "structured", {"language": "python"}) or {"language": "python"})
    artefact = {"content_md": content_md, "produced_by": "solution_worker", "structured": structured}
    patch = merge_artefacts(state, "solution", artefact)
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "solution", {"artefact_kind": "solution"})
    return patch
