from __future__ import annotations
import dspy


class McqAnswerKeyCheckSignature(dspy.Signature):
    """Verify that MCQ answer keys are correct and distractors are plausible."""

    context: str = dspy.InputField(desc="Composed context.")
    mcq_json: str = dspy.InputField(desc="MCQ JSON to verify.")
    description_md: str = dspy.InputField(desc="Problem description.", default="")
    content_md: str = dspy.OutputField(desc="JSON: {valid: bool, corrections: [{index, issue, fixed_correct_indices}], overall_quality: str}.")
    structured: dict = dspy.OutputField(default={})
