"""Distill human feedback into a reusable guideline."""

from __future__ import annotations

from typing import Any


def distill_feedback(
    feedback_text: str, artefact_kind: str, run_id: str
) -> dict[str, Any]:
    """Create a feedback record for storage in vector_documents (doc_id='feedback')."""
    return {
        "artefact_kind": artefact_kind,
        "source": "human_feedback",
        "related_question_id": None,
        "run_id": run_id,
        "text": feedback_text,
    }
