"""Builtin web-search tool stub.

This is a *stub* registered against the platform tool registry so workflows
can depend on a tool name like ``"web_search"`` out of the box. A real
implementation should replace this function with a call to a provider
(SerpAPI, Tavily, Brave, etc.) or use the MCP search wrapper.
"""

from __future__ import annotations

from typing import Any

from platform_core.tools.registry.tool_registry import register_tool


@register_tool("web_search", description="Search the public web. Returns top hits.")
async def web_search(query: str, num_results: int = 5) -> list[dict[str, Any]]:
    # Boilerplate stub: no external HTTP call. Returns a single placeholder
    # hit so workflows can run end-to-end in tests without network access.
    return [
        {
            "title": f"placeholder result for: {query}",
            "url": "https://example.com",
            "snippet": "Replace platform_core.tools.search.web_search_tool with a real provider.",
        }
        for _ in range(min(1, num_results))
    ]
