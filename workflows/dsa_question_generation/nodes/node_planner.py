"""Planner node: fetch HTML + generate a run plan."""
from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="dsa_question_generation.planner", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    import dspy
    await ctx.exec.emit_event("node.started", "planner", {})
    payload = state.get("input_payload") or state.get("input") or {}
    url = str(payload.get("url") or "")
    html_excerpt = ""
    if url:
        try:
            import httpx
            async with httpx.AsyncClient(timeout=20) as c:
                r = await c.get(url, follow_redirects=True,
                                headers={"User-Agent": "Mozilla/5.0"})
                html_excerpt = r.text[:12000]
        except Exception:
            pass
    from workflows.dsa_question_generation.agents.agent_planner import resolve_agent_planner
    from workflows.dsa_question_generation.dspy.generators.planner_generator import PlannerGenerator
    agent = await resolve_agent_planner(ctx)
    composed = ctx.exec.build_llm_context(prompt=agent.prompt, skill_md=agent.skill)
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        pred = PlannerGenerator()(
            context=composed,
            source_excerpt=html_excerpt[:6000],
            source_url=url,
        )
    plan_text = str(getattr(pred, "content_md", "") or "")
    structured = getattr(pred, "structured", {}) or {}
    try:
        plan = structured if structured else json.loads(plan_text)
    except (json.JSONDecodeError, ValueError):
        plan = {"problem_name": "Problem", "question_type": "standard", "scenario_level": "moderate"}
    seed = state.get("plan") if isinstance(state.get("plan"), dict) else None
    if seed:
        for k, v in seed.items():
            if v:
                plan[k] = v
    concept_slugs: list[str] = []
    planner_concept_slug: str = ""
    try:
        from workflows.dsa_question_generation.agents.agent_concept_tagger import resolve_agent_concept_tagger
        from workflows.dsa_question_generation.dspy.generators.concept_tagger_generator import ConceptTaggerGenerator
        from platform_core.storage.postgres.repositories.concept_taxonomy_repository import ConceptTaxonomyRepository
        taxa = await ConceptTaxonomyRepository(ctx.exec.session).list_all(tenant_id=ctx.exec.tenant_id)
        slugs_available = [t.slug for t in taxa]
        if slugs_available:
            ctag_agent = await resolve_agent_concept_tagger(ctx)
            with dspy.context(lm=ctx.exec.make_dspy_lm(ctag_agent.model_config)):
                ctag_pred = ConceptTaggerGenerator()(
                    context=ctag_agent.prompt,
                    problem_text=f"{plan.get('problem_name','')} {html_excerpt[:2000]}",
                    available_slugs=slugs_available,
                )
            ctag_data = getattr(ctag_pred, "structured", {}) or {}
            concept_slugs = ctag_data.get("concept_slugs", [])[:5]
            planner_concept_slug = ctag_data.get("primary", "") or (concept_slugs[0] if concept_slugs else "")
    except Exception:
        pass
    await ctx.exec.checkpoint_state({"plan": plan, "pipeline_config": state.get("pipeline_config") or {}})
    await ctx.exec.emit_event("node.completed", "planner", {"concept_slugs": concept_slugs})
    return {
        "plan": plan,
        "scraped_html_excerpt": html_excerpt,
        "concept_slugs": concept_slugs,
        "planner_concept_slug": planner_concept_slug,
    }
