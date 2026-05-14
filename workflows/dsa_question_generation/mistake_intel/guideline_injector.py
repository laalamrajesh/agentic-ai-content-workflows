"""Prepend distilled guidelines onto worker context."""

from __future__ import annotations


def with_guidelines(
    system_prompt: str, artefact_kind: str, guideline_lines: list[str]
) -> str:
    """Prepend mistake-pattern guidelines to ``system_prompt``."""
    if not guideline_lines:
        return system_prompt
    block = "\n".join(f"- {g.strip()}" for g in guideline_lines if g.strip())
    if not block:
        return system_prompt
    return (
        f"# Authoring guidelines injected for `{artefact_kind}`:\n"
        + block
        + "\n\n"
        + system_prompt
    )
