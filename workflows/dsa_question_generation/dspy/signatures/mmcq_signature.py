from __future__ import annotations
import dspy


class MmcqSignature(dspy.Signature):
    """Generate multiple-correct (select all that apply) questions."""

    context: str = dspy.InputField(desc="Composed context.")
    description_md: str = dspy.InputField(desc="Problem description.")
    count: int = dspy.InputField(default=3)
    retry_hint: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="JSON: {questions: [{stem_md, options:[str], correct_indices:[int], explanation_md}]}.")
    structured: dict = dspy.OutputField(default={})
