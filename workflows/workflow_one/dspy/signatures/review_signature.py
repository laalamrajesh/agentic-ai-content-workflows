"""DSPy signature for the quality reviewer."""

from __future__ import annotations

import dspy


class ReviewSignature(dspy.Signature):
    """Critique and (optionally) revise a draft.

    The reviewer returns a numeric ``score`` in [0, 1], a free-form
    ``critique``, and a ``revised`` version. ``revised`` may be empty if
    no revision is necessary.

    NOTE: ``instructions`` is a reserved name on ``dspy.Signature``, so we
    use ``reviewer_persona`` here. Tenants supply their own reviewer
    instructions via the per-tenant prompt rather than as a field.
    """

    reviewer_persona: str = dspy.InputField(desc="Reviewer instructions / persona.")
    skill: str = dspy.InputField(desc="Optional review rubric markdown.")
    draft: str = dspy.InputField(desc="Draft to review.")

    score: float = dspy.OutputField(desc="Quality score between 0.0 and 1.0.")
    critique: str = dspy.OutputField(desc="Short critique of the draft.")
    revised: str = dspy.OutputField(
        desc="Revised draft that addresses the critique. Empty if unnecessary.",
    )
