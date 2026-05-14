"""Input router node: classify incoming request into a use case."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind
from workflows.dsa_question_generation.pipeline_config import normalize_pipeline_config
from workflows.dsa_question_generation.scrapers.registry import classify_url, is_doc_url

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="dsa_question_generation.input_router", kind=TraceKind.NODE)
async def node_input_router(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "input_router", {})
    payload = (state.get("input") or {})
    if payload.get("use_case"):
        uc = str(payload["use_case"]).upper()
        return {
            "use_case": uc,
            "input_payload": payload,
            "pipeline_config": normalize_pipeline_config(payload.get("config")),
        }
    kind = (payload.get("kind") or "").lower()
    url = str(payload.get("url") or "")
    if kind == "link" and url and is_doc_url(url):
        use_case = "UC_D"
    elif kind == "link" and url and classify_url(url):
        use_case = "UC_A"
    elif kind == "link" and url:
        use_case = await _llm_disambiguate(payload, ctx=ctx) or "UC_A"
    elif kind in ("image", "text"):
        use_case = "UC_B"
    elif kind == "competitor":
        use_case = "UC_C"
    elif kind in ("doc", "batch"):
        use_case = "UC_D"
    else:
        use_case = "UC_A"
    await ctx.exec.emit_event("node.completed", "input_router", {"use_case": use_case})
    return {
        "use_case": use_case,
        "input_payload": payload,
        "pipeline_config": normalize_pipeline_config(payload.get("config")),
    }


async def _llm_disambiguate(payload: dict[str, Any], *, ctx: "ExecutionContext") -> str:
    """Use DSPy to classify an ambiguous URL."""
    try:
        import dspy
        from workflows.dsa_question_generation.agents.agent_input_disambiguator import resolve_agent_input_disambiguator
        from workflows.dsa_question_generation.dspy.generators.input_disambiguator_generator import InputDisambiguatorGenerator
        agent = await resolve_agent_input_disambiguator(ctx)
        with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
            pred = InputDisambiguatorGenerator()(
                context=agent.prompt,
                url=str(payload.get("url") or ""),
                raw_text=str(payload.get("text") or ""),
            )
        result = str(getattr(pred, "content_md", "")).strip()
        for uc in ("UC_A", "UC_B", "UC_C", "UC_D"):
            if uc in result:
                return uc
    except Exception:
        pass
    return "UC_A"
