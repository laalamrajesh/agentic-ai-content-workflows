"""Tool registry smoke tests."""

from __future__ import annotations

import pytest

# Importing the workflow_one custom tools registers them at import time.
import workflows.workflow_one.tools.custom_tools  # noqa: F401
from platform_core.shared.exceptions import ToolNotFoundError
from platform_core.tools.execution.tool_executor import ToolExecutor
from platform_core.tools.registry.tool_registry import (
    get_tool_registry,
    register_tool,
)


def test_builtin_tools_registered() -> None:
    registry = get_tool_registry()
    names = registry.names()
    for expected in ["web_search", "parse_pdf", "ocr_image"]:
        assert expected in names


def test_workflow_one_custom_tool_registered() -> None:
    registry = get_tool_registry()
    assert "workflow_one.text_stats" in registry.names()


@pytest.mark.asyncio
async def test_text_stats_returns_expected_shape() -> None:
    executor = ToolExecutor()
    result = await executor.invoke(
        "workflow_one.text_stats", text="hello world\nsecond line"
    )
    assert result["chars"] == len("hello world\nsecond line")
    assert result["words"] == 4
    assert result["lines"] == 2


@pytest.mark.asyncio
async def test_unknown_tool_raises() -> None:
    executor = ToolExecutor()
    with pytest.raises(ToolNotFoundError):
        await executor.invoke("does_not_exist")


@pytest.mark.asyncio
async def test_register_tool_decorator() -> None:
    @register_tool("test.echo", description="echo")
    async def echo(value: str) -> str:
        return value

    executor = ToolExecutor()
    assert await executor.invoke("test.echo", value="hi") == "hi"
