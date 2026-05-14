from __future__ import annotations
import dspy


class FollowupsSignature(dspy.Signature):
    """Generate follow-up questions that extend the original problem."""

    context: str = dspy.InputField(desc="Composed context.")
    description_md: str = dspy.InputField(desc="Problem description.")
    solution_md: str = dspy.InputField(default="")
    retry_hint: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="3-5 follow-up questions in markdown.")
    structured: dict = dspy.OutputField(desc="JSON: {followups: [{question: str, hint: str}]}.", default={})
