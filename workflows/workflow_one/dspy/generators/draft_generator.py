"""DSPy module that produces drafts using ``DraftSignature``."""

from __future__ import annotations

import dspy

from workflows.workflow_one.dspy.signatures.draft_signature import DraftSignature


class DraftGenerator(dspy.Module):
    """Thin wrapper around ``dspy.Predict``.

    Sub-classing ``Module`` (instead of using ``dspy.Predict`` directly in
    the node) gives workflow authors a place to add caching, post-processing,
    or chain a second predictor without touching the node code.
    """

    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(DraftSignature)

    def forward(self, topic: str, context: str) -> dspy.Prediction:
        return self.predict(topic=topic, context=context)
