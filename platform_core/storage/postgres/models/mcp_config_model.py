"""MCP server configuration per (tenant, workflow, agent, server)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from platform_core.shared.enums import MCPTransport
from platform_core.storage.postgres.base import Base


class MCPConfigModel(Base):
    __tablename__ = "mcp_configs"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "workflow_name",
            "agent_name",
            "server_name",
            name="uq_mcp_configs_tenant_workflow_agent_server",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    workflow_name: Mapped[str] = mapped_column(String(128), nullable=False)
    agent_name: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    server_name: Mapped[str] = mapped_column(String(128), nullable=False)
    transport: Mapped[str] = mapped_column(
        String(16), nullable=False, default=MCPTransport.STDIO.value
    )
    # Free-form server config: e.g. {"command": "...", "args": [...]} for stdio
    # or {"url": "..."} for SSE/HTTP.
    config: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
