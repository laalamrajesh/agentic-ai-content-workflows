from __future__ import annotations
import dspy


class DocClassifySignature(dspy.Signature):
    """Classify a document segment by type and quality."""

    context: str = dspy.InputField(desc="Composed context.")
    segment_text: str = dspy.InputField(desc="Segment to classify.")
    content_md: str = dspy.OutputField(desc="Classification result.")
    structured: dict = dspy.OutputField(desc="JSON: {type, quality_score, action: 'ingest'|'skip'|'manual_review'}.", default={})
