"""MCP client wrapper.

Lazily imports the official ``mcp`` SDK so tests can run without it
installed. Connections are short-lived (one per ``call``) for boilerplate
simplicity; production deployments may want to pool sessions.

Configuration comes from the ``mcp_configs`` table via
:class:`MCPConfigRepository`. Each row has a ``transport`` (stdio / sse /
http) and a free-form ``config`` JSON blob whose shape depends on the
transport.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.observability.tracing import observed, update_current_observation
from platform_core.shared.enums import MCPTransport
from platform_core.shared.exceptions import ConfigurationError, MCPConnectionError
from platform_core.storage.postgres.repositories.mcp_config_repository import (
    MCPConfigRepository,
)


class MCPClient:
    """Per-execution MCP gateway scoped to a tenant + workflow."""

    def __init__(
        self,
        *,
        session: AsyncSession,
        tenant_id: str,
        workflow_name: str,
        agent_name: str = "",
    ) -> None:
        self._session = session
        self._tenant_id = tenant_id
        self._workflow_name = workflow_name
        self._agent_name = agent_name
        self._repo = MCPConfigRepository(session)

    @observed(name="mcp.call", as_type="tool")
    async def call(
        self,
        *,
        server: str,
        tool: str,
        arguments: dict[str, Any] | None = None,
    ) -> Any:
        """Invoke ``tool`` on the configured MCP ``server``."""

        update_current_observation(
            input={"server": server, "tool": tool, "arguments": arguments or {}},
            metadata={
                "tenant_id": self._tenant_id,
                "workflow_name": self._workflow_name,
                "agent_name": self._agent_name,
            },
        )

        cfg = await self._repo.get(
            tenant_id=self._tenant_id,
            workflow_name=self._workflow_name,
            agent_name=self._agent_name,
            server_name=server,
        )
        if cfg is None and self._agent_name:
            # Fall back to workflow-level configuration when no agent-specific
            # row exists.
            cfg = await self._repo.get(
                tenant_id=self._tenant_id,
                workflow_name=self._workflow_name,
                agent_name="",
                server_name=server,
            )
        if cfg is None:
            raise ConfigurationError(
                f"mcp server not configured: tenant={self._tenant_id} "
                f"workflow={self._workflow_name} server={server}"
            )

        try:
            return await _dispatch(
                transport=cfg.transport,
                config=cfg.config,
                tool=tool,
                arguments=arguments or {},
            )
        except Exception as exc:
            raise MCPConnectionError(f"mcp call failed: {server}.{tool}: {exc}") from exc


async def _dispatch(
    *,
    transport: str,
    config: dict[str, Any],
    tool: str,
    arguments: dict[str, Any],
) -> Any:
    """Open a short-lived MCP session and invoke ``tool``.

    Implementation detail: kept as a free function so tests can patch this
    one symbol when mocking MCP behavior.
    """

    # Lazy import: the mcp package isn't always installable in CI sandboxes.
    from mcp import ClientSession  # type: ignore[import-not-found]

    if transport == MCPTransport.STDIO.value:
        from mcp.client.stdio import StdioServerParameters, stdio_client

        params = StdioServerParameters(
            command=config["command"],
            args=config.get("args", []),
            env=config.get("env"),
        )
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool, arguments)
            return _result_to_dict(result)

    if transport == MCPTransport.SSE.value:
        from mcp.client.sse import sse_client

        async with sse_client(config["url"]) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool, arguments)
            return _result_to_dict(result)

    raise ConfigurationError(f"unsupported MCP transport: {transport}")


def _result_to_dict(result: Any) -> dict[str, Any]:
    """Best-effort conversion of an MCP tool result to a plain dict."""

    if hasattr(result, "model_dump"):
        return result.model_dump()
    if isinstance(result, dict):
        return result
    return {"value": str(result)}
