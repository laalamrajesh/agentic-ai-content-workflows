"""Serialize rubric failures for generator retry prompts."""

from __future__ import annotations

from workflows.dsa_question_generation.reviewer.rubric_loader import Rubric
from workflows.dsa_question_generation.reviewer.verdict import ScoreBreakdown


def format_rubric_retry_hint(
    scores: ScoreBreakdown,
    rubric: Rubric,
) -> str:
    """Human-readable block injected into the node prompt on automatic retry."""
    verdict = verdict_of_scores(scores, rubric)
    top_dim = _worst_dim(scores)
    lines = [
        f"Previous attempt failed agentic review: **{verdict}** "
        f"(weighted score {scores.weighted_overall:.3f}; pass ≥ {rubric.pass_threshold}).",
        f"Prioritize fixing dimension **{top_dim}** and any auto-fail dimension below threshold.",
        "",
        "Per-dimension feedback:",
    ]
    th = rubric.pass_threshold
    for dim in rubric.dimensions:
        sid = dim.id_
        sc = scores.per_dim.get(sid)
        if sc is None:
            continue
        comment = (scores.dim_comments.get(sid) or "").strip()
        flag = " (AUTO-FAIL)" if sid in rubric.auto_fail_dimensions and sc < th else ""
        if sc < th or sid in rubric.auto_fail_dimensions:
            lines.append(f"- **{sid}** = {sc:.3f}{flag}: {comment or 'below threshold'}")
    if len(lines) <= 4:
        lines.append("(No dimension detail — tighten overall quality.)")
    return "\n".join(lines)


def _worst_dim(scores: ScoreBreakdown) -> str:
    if not scores.per_dim:
        return "unknown"
    return min(scores.per_dim, key=lambda k: scores.per_dim[k])


def verdict_of_scores(scores: ScoreBreakdown, rubric: Rubric) -> str:
    from workflows.dsa_question_generation.reviewer.verdict import verdict_of
    return verdict_of(scores, rubric)
