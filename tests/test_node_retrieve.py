"""End-to-end-ish test of the retrieve node with a fully mocked NodeExecutor.

Exercises the contract between LangGraph nodes and the platform helper
without requiring a database or LLM.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from workflows.workflow_one.nodes.node_retrieve import node_retrieve


@pytest.mark.asyncio
async def test_node_retrieve_passes_topic_and_records_trace() -> None:
    fake_hits = [
        {"doc_id": "a", "content": "x", "score": 0.9, "metadata": {}},
        {"doc_id": "b", "content": "y", "score": 0.8, "metadata": {}},
    ]
    fake_exec = SimpleNamespace(retrieve=AsyncMock(return_value=fake_hits))
    fake_ctx = SimpleNamespace(exec=fake_exec)

    state = {"input": {"topic": "agentic workflows"}, "trace": []}
    result = await node_retrieve(state, ctx=fake_ctx)

    fake_exec.retrieve.assert_awaited_once_with("agentic workflows", k=5)
    assert result["retrieval_hits"] == fake_hits
    assert result["trace"][-1]["node"] == "retrieve"
    assert result["trace"][-1]["num_hits"] == 2


@pytest.mark.asyncio
async def test_node_retrieve_skips_when_topic_missing() -> None:
    fake_exec = SimpleNamespace(retrieve=AsyncMock())
    fake_ctx = SimpleNamespace(exec=fake_exec)

    result = await node_retrieve({"input": {}, "trace": []}, ctx=fake_ctx)
    fake_exec.retrieve.assert_not_called()
    assert result["retrieval_hits"] == []
