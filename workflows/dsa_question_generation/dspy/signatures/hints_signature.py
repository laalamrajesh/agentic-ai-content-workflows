from __future__ import annotations
import dspy


class HintsSignature(dspy.Signature):
    """Generate progressive hints for a problem without revealing the solution."""

    context: str = dspy.InputField(desc="Composed context.")
    description_md: str = dspy.InputField(desc="Problem description.")
    solution_md: str = dspy.InputField(default="")
    retry_hint: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="3-5 progressive hints in markdown list format.")
    structured: dict = dspy.OutputField(desc="JSON: {hints: [str]}.", default={})
