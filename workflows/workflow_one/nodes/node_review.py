"""Node 3: critique and (optionally) revise the draft using DSPy."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import dspy

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind
from workflows.workflow_one.agents.agent_two import resolve_agent_two
from workflows.workflow_one.dspy.reviewers.quality_reviewer import QualityReviewer

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="workflow_one.review", kind=TraceKind.NODE)
async def node_review(
    state: dict[str, Any],
    *,
    ctx: ExecutionContext,
) -> dict[str, Any]:
    draft: str = state.get("draft", "")

    agent = await resolve_agent_two(ctx)
    reviewer = QualityReviewer()
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        prediction = reviewer(
            reviewer_persona=agent.prompt,
            skill=agent.skill or "",
            draft=draft,
        )

    new_trace = list(state.get("trace") or [])
    new_trace.append(
        {
            "node": "review",
            "score": prediction.score,
            "critique_chars": len(prediction.critique),
        }
    )

    return {
        "review": {
            "score": prediction.score,
            "critique": prediction.critique,
            "revised": prediction.revised,
        },
        "trace": new_trace,
    }
