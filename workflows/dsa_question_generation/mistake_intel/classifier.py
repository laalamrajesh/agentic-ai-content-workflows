"""Failure signature for pattern upserts."""

from __future__ import annotations

import re
import unicodedata


def signature_of(
    *,
    artefact_kind: str,
    verdict: str,
    per_dim_comments: dict[str, str],
    per_dim_scores: dict[str, float],
) -> tuple[str, str, str]:
    """Return a (kind, failing_dim, normalized_comment) tuple."""
    failing = None
    worst = 10.0
    for dim, score in per_dim_scores.items():
        if score < worst:
            worst = score
            failing = dim
    if failing is None:
        failing = "unknown"
    comment = str(per_dim_comments.get(failing) or per_dim_comments.get("_overall") or "").strip()
    norm = unicodedata.normalize("NFKC", comment).lower()
    norm = re.sub(r"\s+", " ", norm)[:220]
    return artefact_kind, failing, norm
