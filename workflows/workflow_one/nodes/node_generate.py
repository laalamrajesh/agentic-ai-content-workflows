"""Node 2: draft generation using DSPy + per-tenant prompt and skill."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import dspy

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind
from workflows.workflow_one.agents.agent_one import resolve_agent_one
from workflows.workflow_one.dspy.generators.draft_generator import DraftGenerator

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="workflow_one.generate", kind=TraceKind.NODE)
async def node_generate(
    state: dict[str, Any],
    *,
    ctx: ExecutionContext,
) -> dict[str, Any]:
    """Compose final LLM context (prompt + skill + retrieval) and run DSPy."""

    topic: str = (state.get("input") or {}).get("topic", "").strip()
    hits = state.get("retrieval_hits") or []

    agent = await resolve_agent_one(ctx)
    composed = ctx.exec.build_llm_context(
        prompt=agent.prompt,
        skill_md=agent.skill,
        retrieval_hits=hits,
    )

    generator = DraftGenerator()
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        prediction = generator(topic=topic, context=composed)

    new_trace = list(state.get("trace") or [])
    new_trace.append({"node": "generate", "draft_chars": len(prediction.draft)})

    return {
        "draft": prediction.draft,
        "trace": new_trace,
    }
