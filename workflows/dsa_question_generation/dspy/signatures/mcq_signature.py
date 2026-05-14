from __future__ import annotations
import dspy


class McqSignature(dspy.Signature):
    """Generate single-correct multiple-choice questions.

    Return strict JSON: {questions: [{stem_md, options:[str], correct_indices:[int], explanation_md, concept_slugs:[str], difficulty}]}.
    """

    context: str = dspy.InputField(desc="Composed context.")
    description_md: str = dspy.InputField(desc="Problem description.")
    count: int = dspy.InputField(desc="Target number of questions.", default=5)
    retry_hint: str = dspy.InputField(default="")
    reviewer_feedback: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="Strict JSON with questions array.")
    structured: dict = dspy.OutputField(default={})
