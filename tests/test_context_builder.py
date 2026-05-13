"""Tests for the LLM context builder (PRD section 2.5)."""

from __future__ import annotations

from platform_core.memory.retrieval.context_builder import (
    build_llm_context,
    build_mcp_block,
    build_retrieval_block,
)


def test_build_retrieval_block_empty() -> None:
    assert build_retrieval_block([]) == ""


def test_build_retrieval_block_renders_hits() -> None:
    hits = [
        {"doc_id": "a", "content": "hello world", "score": 0.9, "metadata": {}},
        {"doc_id": "b", "content": "another", "score": 0.7, "metadata": {}},
    ]
    rendered = build_retrieval_block(hits)
    assert "Retrieved context" in rendered
    assert "hello world" in rendered
    assert "another" in rendered


def test_build_mcp_block_empty() -> None:
    assert build_mcp_block([]) == ""


def test_build_llm_context_concatenates_in_order() -> None:
    out = build_llm_context(
        prompt="PROMPT",
        skill_md="SKILL",
        retrieval_hits=[
            {"doc_id": "x", "content": "RETRIEVED", "score": 1.0, "metadata": {}}
        ],
        mcp_payloads=[{"server": "s", "tool": "t", "result": "MCP"}],
    )
    # The four sections must appear in PRD order.
    p_idx = out.index("PROMPT")
    s_idx = out.index("SKILL")
    r_idx = out.index("RETRIEVED")
    m_idx = out.index("MCP")
    assert p_idx < s_idx < r_idx < m_idx


def test_build_llm_context_just_prompt() -> None:
    assert build_llm_context(prompt="hello") == "hello"
