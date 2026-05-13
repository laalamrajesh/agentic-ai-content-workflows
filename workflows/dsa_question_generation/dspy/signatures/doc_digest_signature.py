from __future__ import annotations
import dspy


class DocDigestSignature(dspy.Signature):
    """Summarize a document segment for storage."""

    context: str = dspy.InputField(desc="Composed context.")
    segment_text: str = dspy.InputField(desc="Segment to digest.")
    content_md: str = dspy.OutputField(desc="Concise digest/summary of the segment.")
    structured: dict = dspy.OutputField(default={})
