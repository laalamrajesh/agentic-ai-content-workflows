from __future__ import annotations
import dspy


class TitlesSignature(dspy.Signature):
    """Generate multiple title variants for a problem."""

    context: str = dspy.InputField(desc="Composed context.")
    description_md: str = dspy.InputField(desc="Problem description.")
    plan_summary: str = dspy.InputField(default="")
    retry_hint: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="JSON array of 3-5 title variants.")
    structured: dict = dspy.OutputField(desc="JSON: {titles: [str], recommended: str}.", default={})
