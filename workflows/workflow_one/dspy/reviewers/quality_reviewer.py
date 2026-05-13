"""DSPy reviewer module backed by ``ReviewSignature``."""

from __future__ import annotations

import dspy

from workflows.workflow_one.dspy.signatures.review_signature import ReviewSignature


class QualityReviewer(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        # ``ChainOfThought`` is a small step up from ``Predict`` and is a
        # good default for review-style tasks.
        self.review = dspy.ChainOfThought(ReviewSignature)

    def forward(self, reviewer_persona: str, skill: str, draft: str) -> dspy.Prediction:
        return self.review(
            reviewer_persona=reviewer_persona,
            skill=skill,
            draft=draft,
        )
