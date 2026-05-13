"""Description artefact node."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

import dspy

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind
from platform_core.memory.retrieval.domain_retrieval import (
    similar_questions,
    competitor_examples,
    recent_feedback,
    rubric_history,
)
from workflows.dsa_question_generation.agents.agent_description import resolve_agent_description
from workflows.dsa_question_generation.dspy.generators.description_generator import DescriptionGenerator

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


def _format_hits(hits: list) -> str:
    lines = []
    for h in hits or []:
        if isinstance(h, dict):
            title = h.get("metadata", {}).get("title") or h.get("content", "")[:80]
        else:
            title = getattr(h, "content", "")[:80]
        if title:
            lines.append(f"- {title}")
    return "\n".join(lines)


def _format_feedback_list(items: list) -> str:
    return "\n".join(
        str(i.get("text", "") or i.get("artefact_kind", ""))[:200] for i in (items or [])
    )


def _format_rubric_hist(items: list) -> str:
    return "\n".join(
        f"- [{i.get('verdict', '?')}] {i.get('content_md', '')[:200]}" for i in (items or [])
    )


@traced(name="dsa_question_generation.description", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "description", {})
    plan = state.get("plan") or {}
    concept_slug = state.get("planner_concept_slug")
    hits = await similar_questions(
        ctx.exec.session,
        tenant_id=ctx.exec.tenant_id,
        workflow_name=ctx.exec.workflow_name,
        query=plan.get("problem_name", ""),
        k=3,
    )
    market = await competitor_examples(
        ctx.exec.session,
        tenant_id=ctx.exec.tenant_id,
        workflow_name=ctx.exec.workflow_name,
        concept_slug=concept_slug,
        k=2,
    )
    feedback = await recent_feedback(
        ctx.exec.session,
        tenant_id=ctx.exec.tenant_id,
        workflow_name=ctx.exec.workflow_name,
        artefact_kind="description",
        k=5,
    )
    rhist = await rubric_history(
        ctx.exec.session,
        tenant_id=ctx.exec.tenant_id,
        workflow_name=ctx.exec.workflow_name,
        node_name="description",
        limit=10,
    )
    agent = await resolve_agent_description(ctx)
    composed = ctx.exec.build_llm_context(
        prompt=agent.prompt,
        skill_md=agent.skill,
        retrieval_hits=[
            {"doc_id": "q", "content": h.content, "score": h.score, "metadata": h.metadata}
            for h in hits
        ],
    )
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        pred = DescriptionGenerator()(
            context=composed,
            plan_summary=_summarize_plan(plan),
            retry_hint=(state.get("retry_rubric_hints") or {}).get("description", ""),
            reviewer_feedback=_format_feedback_list(feedback),
            rubric_history=_format_rubric_hist(rhist),
            market_examples=_format_hits(market),
        )
    content_md = str(getattr(pred, "content_md", "") or "")
    structured = dict(getattr(pred, "structured", {}) or {})
    artefact = {"content_md": content_md, "produced_by": "description_worker", "structured": structured}
    patch = merge_artefacts(state, "description", artefact)
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "description", {"artefact_kind": "description"})
    return patch
