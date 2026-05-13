from __future__ import annotations
import dspy


class EditorialPlannerSignature(dspy.Signature):
    """Plan editorial solutions: which approaches to cover and in what order."""

    context: str = dspy.InputField(desc="Composed context.")
    description_md: str = dspy.InputField(desc="Problem description.")
    solution_md: str = dspy.InputField(desc="Reference solution.", default="")
    retry_hint: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="Editorial plan in JSON: {approaches: [{label, intuition_seed, time_complexity, space_complexity}]}.")
    structured: dict = dspy.OutputField(default={})
