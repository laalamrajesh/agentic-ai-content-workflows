"""LLM context assembly per PRD section 2.5.

Final LLM context = Prompt + Skill markdown + Vector retrieval data + MCP
external data. This module formats the *retrieval* and *MCP* sections so
nodes can concatenate them with the prompt and skill.
"""

from __future__ import annotations

from typing import Any

from platform_core.shared.types import RetrievalHit
from platform_core.shared.utils import truncate


def build_retrieval_block(
    hits: list[RetrievalHit],
    *,
    title: str = "Retrieved context",
    max_chars_per_hit: int = 1200,
) -> str:
    """Format retrieval hits into a markdown block suitable for LLM input."""

    if not hits:
        return ""
    lines: list[str] = [f"## {title}"]
    for i, hit in enumerate(hits, start=1):
        lines.append(f"### [{i}] {hit['doc_id']} (score={hit['score']:.3f})")
        lines.append(truncate(hit["content"], max_chars_per_hit))
        lines.append("")
    return "\n".join(lines).strip()


def build_mcp_block(
    payloads: list[dict[str, Any]],
    *,
    title: str = "External MCP data",
    max_chars_per_payload: int = 1200,
) -> str:
    """Format MCP responses into a markdown block."""

    if not payloads:
        return ""
    lines: list[str] = [f"## {title}"]
    for i, payload in enumerate(payloads, start=1):
        server = payload.get("server", "?")
        tool = payload.get("tool", "?")
        lines.append(f"### [{i}] {server}.{tool}")
        body = payload.get("result")
        lines.append(truncate(str(body), max_chars_per_payload))
        lines.append("")
    return "\n".join(lines).strip()


def build_llm_context(
    *,
    prompt: str,
    skill_md: str | None = None,
    retrieval_hits: list[RetrievalHit] | None = None,
    mcp_payloads: list[dict[str, Any]] | None = None,
) -> str:
    """Concatenate prompt + skill + retrieval + MCP blocks (PRD 2.5)."""

    parts: list[str] = [prompt.strip()]
    if skill_md:
        parts.append(skill_md.strip())
    if retrieval_hits:
        parts.append(build_retrieval_block(retrieval_hits))
    if mcp_payloads:
        parts.append(build_mcp_block(mcp_payloads))
    return "\n\n".join(p for p in parts if p)
