"""Convenience wrapper for an MCP-served search server.

Many search providers expose an MCP server; rather than every workflow
re-deriving the call shape, this helper standardizes the arguments. It
does not bundle any provider keys.
"""

from __future__ import annotations

from typing import Any

from platform_core.tools.mcp.mcp_client import MCPClient


class SearchMCP:
    SERVER_NAME_DEFAULT = "search"

    def __init__(self, client: MCPClient, *, server_name: str | None = None) -> None:
        self._client = client
        self._server = server_name or self.SERVER_NAME_DEFAULT

    async def search(self, query: str, *, num_results: int = 5) -> Any:
        return await self._client.call(
            server=self._server,
            tool="search",
            arguments={"query": query, "num_results": num_results},
        )
