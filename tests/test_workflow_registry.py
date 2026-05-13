"""Workflow registry smoke tests."""

from __future__ import annotations

import pytest

from workflows.workflow_registry import WORKFLOW_REGISTRY


def test_workflow_one_is_registered() -> None:
    assert "workflow_one" in WORKFLOW_REGISTRY


def test_workflow_two_is_not_registered_by_default() -> None:
    # The skeletons exist on disk but should not be registered until the
    # workflow team builds them and adds them to the registry.
    assert "workflow_two" not in WORKFLOW_REGISTRY
    assert "workflow_three" not in WORKFLOW_REGISTRY


def test_workflow_one_build_graph_compiles() -> None:
    """The compiled graph should build without invoking any node logic.

    We pass a dummy ctx because ``build_graph(ctx)`` only uses ``ctx`` to
    bind it into nodes via ``functools.partial``; the nodes are never
    invoked here.
    """

    class _DummyCtx:
        tenant_id = "test"
        workflow_name = "workflow_one"
        execution_id = "00000000-0000-0000-0000-000000000000"

    builder = WORKFLOW_REGISTRY["workflow_one"]
    graph = builder(_DummyCtx())
    assert graph is not None
    # CompiledStateGraph exposes ``ainvoke``; we only check the attribute
    # exists rather than calling it (would need a running event loop and
    # mocked DB / LLM).
    assert hasattr(graph, "ainvoke")


@pytest.mark.parametrize("name", ["workflow_two", "workflow_three"])
def test_skeleton_workflows_raise_not_implemented(name: str) -> None:
    module = __import__(f"workflows.{name}.workflow", fromlist=["build_graph"])
    with pytest.raises(NotImplementedError):
        module.build_graph(object())
