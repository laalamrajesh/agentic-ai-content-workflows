"""Build a markdown snapshot of a single artefact for review."""

from __future__ import annotations

from typing import Any


def artefact_markdown_snapshot(state: dict[str, Any], artefact_kind: str) -> str:
    """Return the current content_md of ``artefact_kind`` from state.

    Used by the reviewer and the manual gate to snapshot what is being reviewed.
    Returns empty string if the artefact is not yet present.
    """
    artefacts = state.get("artefacts") or {}
    art = artefacts.get(artefact_kind) or {}
    return str(art.get("content_md") or "")
