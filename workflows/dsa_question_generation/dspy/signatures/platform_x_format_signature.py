from __future__ import annotations
import dspy


class PlatformXFormatSignature(dspy.Signature):
    """Format a problem into Platform X markdown format."""

    context: str = dspy.InputField(desc="Composed context.")
    vision_extracted_json: str = dspy.InputField(desc="Structured problem data.")
    retry_hint: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="Platform X markdown format.")
    structured: dict = dspy.OutputField(default={})
