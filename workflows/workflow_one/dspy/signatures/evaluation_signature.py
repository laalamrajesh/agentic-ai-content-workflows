"""DSPy signature for offline evaluation."""

from __future__ import annotations

import dspy


class EvaluationSignature(dspy.Signature):
    """Score a workflow output against an expected answer."""

    expected: str = dspy.InputField(desc="Expected output / reference answer.")
    actual: str = dspy.InputField(desc="Actual workflow output.")

    score: float = dspy.OutputField(desc="Similarity score between 0.0 and 1.0.")
    rationale: str = dspy.OutputField(desc="Explanation for the score.")
