"""Rubric-based evaluator for offline eval."""
from __future__ import annotations
from typing import Any


async def evaluate_with_rubric(
    *,
    ctx: Any,
    artefact_kind: str,
    content_md: str,
    platform: str = "platform_x",
) -> dict[str, Any]:
    """Score content_md with the rubric for artefact_kind and return breakdown."""
    from workflows.dsa_question_generation.reviewer.rubric_loader import load_rubric
    from workflows.dsa_question_generation.reviewer.scorer import agentic_score
    from workflows.dsa_question_generation.reviewer.verdict import verdict_of
    rubric = await load_rubric(ctx, platform=platform, artefact_kind=artefact_kind)
    scores = await agentic_score(ctx=ctx, rubric=rubric, snapshot_md=content_md)
    verdict = verdict_of(scores, rubric)
    return {
        "verdict": verdict,
        "weighted_overall": scores.weighted_overall,
        "per_dim": scores.per_dim,
    }
