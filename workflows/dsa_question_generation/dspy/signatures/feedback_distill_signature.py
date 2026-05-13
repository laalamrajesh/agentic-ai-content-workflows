from __future__ import annotations
import dspy


class FeedbackDistillSignature(dspy.Signature):
    """Distill human feedback into actionable guidelines."""

    context: str = dspy.InputField(desc="Composed context.")
    feedback_text: str = dspy.InputField(desc="Raw human feedback.")
    artefact_kind: str = dspy.InputField(desc="Artefact kind the feedback is about.")
    content_md: str = dspy.OutputField(desc="Distilled guideline in 1-3 bullet points.")
    structured: dict = dspy.OutputField(desc="JSON: {guideline: str, applies_to: str, severity: 'low'|'medium'|'high'}.", default={})
