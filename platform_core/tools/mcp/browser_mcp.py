"""Convenience wrapper for an MCP-served browser server (e.g. Playwright)."""

from __future__ import annotations

from typing import Any

from platform_core.tools.mcp.mcp_client import MCPClient


class BrowserMCP:
    SERVER_NAME_DEFAULT = "browser"

    def __init__(self, client: MCPClient, *, server_name: str | None = None) -> None:
        self._client = client
        self._server = server_name or self.SERVER_NAME_DEFAULT

    async def fetch(self, url: str) -> Any:
        return await self._client.call(
            server=self._server,
            tool="fetch",
            arguments={"url": url},
        )

    async def screenshot(self, url: str) -> Any:
        return await self._client.call(
            server=self._server,
            tool="screenshot",
            arguments={"url": url},
        )
