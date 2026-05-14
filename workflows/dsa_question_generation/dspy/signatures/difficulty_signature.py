from __future__ import annotations
import dspy


class DifficultySignature(dspy.Signature):
    """Assess the difficulty of a competitive programming problem."""

    context: str = dspy.InputField(desc="Composed context.")
    description_md: str = dspy.InputField(desc="Problem description.")
    solution_md: str = dspy.InputField(desc="Reference solution.", default="")
    retry_hint: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="Difficulty assessment: Easy/Medium/Hard with reasoning.")
    structured: dict = dspy.OutputField(desc="JSON: {difficulty: 'easy'|'medium'|'hard', rating: 1-10, reasoning: str}.", default={})
