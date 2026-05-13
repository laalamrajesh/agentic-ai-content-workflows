from __future__ import annotations
import dspy


class DocSegmentsSignature(dspy.Signature):
    """Segment a document into discrete problem/question chunks."""

    context: str = dspy.InputField(desc="Composed context.")
    doc_text: str = dspy.InputField(desc="Document text to segment.")
    content_md: str = dspy.OutputField(desc="JSON: {segments: [{text, type, title}]}.")
    structured: dict = dspy.OutputField(default={})
