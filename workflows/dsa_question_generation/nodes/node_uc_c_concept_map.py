"""UC-C: Map competitor problem to internal concept taxonomy stub."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

import dspy

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="dsa_question_generation.uc_c_concept_map", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "uc_c_concept_map", {})
    competitor_analysis = state.get("competitor_analysis") or {}
    analysis_md = str(competitor_analysis.get("content_md", ""))
    concept_slugs: list[str] = []
    try:
        from workflows.dsa_question_generation.agents.agent_concept_tagger import resolve_agent_concept_tagger
        from workflows.dsa_question_generation.dspy.generators.concept_tagger_generator import ConceptTaggerGenerator
        from platform_core.storage.postgres.repositories.concept_taxonomy_repository import ConceptTaxonomyRepository
        taxa = await ConceptTaxonomyRepository(ctx.exec.session).list_all(tenant_id=ctx.exec.tenant_id)
        slugs_available = [t.slug for t in taxa]
        if slugs_available:
            agent = await resolve_agent_concept_tagger(ctx)
            with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
                pred = ConceptTaggerGenerator()(
                    context=agent.prompt,
                    problem_text=analysis_md[:3000],
                    available_slugs=slugs_available,
                )
            ctag_data = getattr(pred, "structured", {}) or {}
            concept_slugs = ctag_data.get("concept_slugs", [])[:5]
    except Exception:
        pass
    patch: dict[str, Any] = {"concept_slugs": concept_slugs}
    await ctx.exec.emit_event("node.completed", "uc_c_concept_map", {"concept_slugs": concept_slugs})
    return patch
