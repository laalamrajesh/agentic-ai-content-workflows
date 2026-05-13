from __future__ import annotations
import dspy
from workflows.dsa_question_generation.dspy.signatures.review_signature import ReviewSignature


class AgenticReviewPlatformX(dspy.Module):
    """Review artefacts for Platform X format."""

    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.ChainOfThought(ReviewSignature)

    def forward(self, *, task_brief: str, payload: dict, reviewer_feedback: str = "", rubric_history: str = "", exemplars: str = "") -> dspy.Prediction:
        return self.predict(task_brief=task_brief, payload=payload, reviewer_feedback=reviewer_feedback, rubric_history=rubric_history, exemplars=exemplars)
