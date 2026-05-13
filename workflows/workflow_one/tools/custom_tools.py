"""Custom tools for ``workflow_one``.

Importing this module is enough to register the tools with the platform's
process-wide :class:`ToolRegistry`. Workflows should expose any custom
tool through this pattern so they're invocable via ``ctx.exec.invoke_tool()``.
"""

from __future__ import annotations

from typing import Any

from platform_core.tools.registry.tool_registry import register_tool


@register_tool(
    "workflow_one.text_stats",
    description="Compute simple text statistics (chars, words, lines).",
)
async def text_stats(text: str) -> dict[str, Any]:
    cleaned = text or ""
    return {
        "chars": len(cleaned),
        "words": len(cleaned.split()),
        "lines": cleaned.count("\n") + (1 if cleaned else 0),
    }
