"""UC-C: Scrape competitor problem page stub."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

import dspy

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="dsa_question_generation.uc_c_scrape", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "uc_c_scrape", {})
    payload = state.get("input_payload") or state.get("input") or {}
    url = str(payload.get("url") or "")
    raw_html = ""
    if url:
        try:
            import httpx
            async with httpx.AsyncClient(timeout=20) as c:
                r = await c.get(url, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"})
                raw_html = r.text[:20000]
        except Exception:
            pass

    from workflows.dsa_question_generation.agents.agent_competitor_analyst import resolve_agent_competitor_analyst
    from workflows.dsa_question_generation.dspy.generators.competitor_analyst_generator import CompetitorAnalystGenerator
    agent = await resolve_agent_competitor_analyst(ctx)
    composed = ctx.exec.build_llm_context(prompt=agent.prompt, skill_md=agent.skill)
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        pred = CompetitorAnalystGenerator()(
            context=composed,
            source_url=url,
            raw_html=raw_html[:8000],
        )
    content_md = str(getattr(pred, "content_md", "") or "")
    structured = dict(getattr(pred, "structured", {}) or {})
    patch: dict[str, Any] = {
        "competitor_raw_html": raw_html,
        "competitor_analysis": {"content_md": content_md, "structured": structured},
    }
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "uc_c_scrape", {})
    return patch
