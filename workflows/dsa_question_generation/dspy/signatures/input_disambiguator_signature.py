from __future__ import annotations
import dspy


class InputDisambiguatorSignature(dspy.Signature):
    """Classify an ambiguous input into the correct use case."""

    context: str = dspy.InputField(desc="Composed context.")
    url: str = dspy.InputField(desc="URL to classify.", default="")
    raw_text: str = dspy.InputField(desc="Raw text input.", default="")
    content_md: str = dspy.OutputField(desc="Use case classification: UC_A|UC_B|UC_C|UC_D.")
    structured: dict = dspy.OutputField(desc="JSON: {use_case: str, confidence: float, reasoning: str}.", default={})
