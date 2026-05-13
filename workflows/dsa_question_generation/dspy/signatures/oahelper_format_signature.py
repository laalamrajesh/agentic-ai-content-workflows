from __future__ import annotations
import dspy


class OahelperFormatSignature(dspy.Signature):
    """Format a problem into the OAHelper JSON format."""

    context: str = dspy.InputField(desc="Composed context.")
    vision_extracted_json: str = dspy.InputField(desc="Structured problem data from vision extraction.")
    retry_hint: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="OAHelper-format JSON.")
    structured: dict = dspy.OutputField(default={})
