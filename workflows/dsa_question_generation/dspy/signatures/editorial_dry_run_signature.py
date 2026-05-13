from __future__ import annotations
import dspy


class EditorialDryRunSignature(dspy.Signature):
    """Generate a dry-run walkthrough (step-by-step trace) for an editorial solution."""

    context: str = dspy.InputField(desc="Composed context.")
    editorial_md: str = dspy.InputField(desc="Editorial solution to trace through.")
    description_md: str = dspy.InputField(desc="Problem description.")
    retry_hint: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="Step-by-step dry run trace with example input/output.")
    structured: dict = dspy.OutputField(default={})
