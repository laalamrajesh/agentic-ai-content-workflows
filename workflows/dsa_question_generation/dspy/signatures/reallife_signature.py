from __future__ import annotations
import dspy


class ReallifeSignature(dspy.Signature):
    """Generate real-world scenario context for a problem."""

    context: str = dspy.InputField(desc="Composed context.")
    description_md: str = dspy.InputField(desc="Problem description.")
    plan_summary: str = dspy.InputField(default="")
    retry_hint: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="Real-world scenario mapping for the problem in markdown.")
    structured: dict = dspy.OutputField(default={})
