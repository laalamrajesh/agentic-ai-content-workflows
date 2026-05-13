"""Prompt model. Tenant-scoped, versioned prompts keyed by (workflow, agent, key)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from platform_core.storage.postgres.base import Base


class PromptModel(Base):
    __tablename__ = "prompts"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "workflow_name",
            "agent_name",
            "key",
            "version",
            name="uq_prompts_tenant_workflow_agent_key_version",
        ),
        Index(
            "ix_prompts_lookup",
            "tenant_id",
            "workflow_name",
            "agent_name",
            "key",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    workflow_name: Mapped[str] = mapped_column(String(128), nullable=False)
    # ``agent_name`` may be empty string when a prompt is workflow-level
    # rather than agent-level; we keep the column NOT NULL for clean indexing.
    agent_name: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    key: Mapped[str] = mapped_column(String(128), nullable=False)
    version: Mapped[int] = mapped_column(BigInteger, nullable=False, default=1)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
