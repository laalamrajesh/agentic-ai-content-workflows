from __future__ import annotations
import dspy


class TextualQSignature(dspy.Signature):
    """Generate textual (open-ended) questions about a problem."""

    context: str = dspy.InputField(desc="Composed context.")
    description_md: str = dspy.InputField(desc="Problem description.")
    count: int = dspy.InputField(default=3)
    retry_hint: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="JSON: {questions: [{question_md, answer_md, concept_slugs:[str]}]}.")
    structured: dict = dspy.OutputField(default={})
