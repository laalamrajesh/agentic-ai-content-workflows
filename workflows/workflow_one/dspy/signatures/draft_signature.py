"""DSPy signature for the draft generator."""

from __future__ import annotations

import dspy


class DraftSignature(dspy.Signature):
    """Generate a concise draft answer about ``topic`` grounded in ``context``."""

    topic: str = dspy.InputField(desc="The user-provided topic.")
    context: str = dspy.InputField(
        desc="Composed prompt + skill + retrieval block (PRD section 2.5).",
    )
    draft: str = dspy.OutputField(desc="The generated draft.")
