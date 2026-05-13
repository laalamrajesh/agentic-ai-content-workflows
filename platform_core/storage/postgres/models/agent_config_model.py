"""Agent configuration model: model + DSPy settings per (tenant, workflow, agent)."""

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

from platform_core.storage.postgres.base import Base


class AgentConfigModel(Base):
    __tablename__ = "agent_configs"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "workflow_name",
            "agent_name",
            name="uq_agent_configs_tenant_workflow_agent",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    workflow_name: Mapped[str] = mapped_column(String(128), nullable=False)
    agent_name: Mapped[str] = mapped_column(String(128), nullable=False)
    # LiteLLM kwargs (model, temperature, ...). See platform_core.shared.types.ModelConfig.
    model_config_json: Mapped[dict[str, Any]] = mapped_column(
        "model_config", JSONB, nullable=False, default=dict
    )
    # DSPy adapter / cache flags. See platform_core.shared.types.DSPyConfig.
    dspy_config: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        server_onupdate=func.now(),
        nullable=False,
    )
