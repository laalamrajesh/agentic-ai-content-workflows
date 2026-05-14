"""Weighted PASS / FAIL / NEEDS_REVIEW from per-dimension scores."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from workflows.dsa_question_generation.reviewer.rubric_loader import Rubric

Verdict = Literal["PASS", "FAIL", "NEEDS_REVIEW"]


@dataclass(frozen=True)
class ScoreBreakdown:
    weighted_overall: float
    per_dim: dict[str, float]
    dim_comments: dict[str, str]
    aggregate: float = 0.0
    reviewer_model: str | None = None

    def __post_init__(self) -> None:
        if not self.aggregate:
            object.__setattr__(self, "aggregate", self.weighted_overall)


def verdict_of(scores: ScoreBreakdown, rubric: Rubric) -> Verdict:
    th = rubric.pass_threshold
    ov = scores.weighted_overall
    for dim in rubric.auto_fail_dimensions:
        v = scores.per_dim.get(dim, 1.0)
        if v < th:
            return "FAIL"
    if ov >= th:
        return "PASS"
    if ov >= th - 0.10:
        return "NEEDS_REVIEW"
    return "FAIL"
