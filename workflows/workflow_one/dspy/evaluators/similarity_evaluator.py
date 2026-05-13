"""DSPy module that scores actual vs. expected outputs."""

from __future__ import annotations

import dspy

from workflows.workflow_one.dspy.signatures.evaluation_signature import EvaluationSignature


class SimilarityEvaluator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.judge = dspy.ChainOfThought(EvaluationSignature)

    def forward(self, expected: str, actual: str) -> dspy.Prediction:
        return self.judge(expected=expected, actual=actual)
