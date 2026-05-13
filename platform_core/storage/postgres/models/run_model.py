"""DSA Question Generation run row.

One row per end-user workflow invocation. Tracks the lifecycle status,
stores the last known state blob (for progressive disclosure in the UI),
and links back to the generic workflow_executions row.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from platform_core.storage.postgres.base import Base


class RunModel(Base):
    __tablename__ = "runs"
    __table_args__ = (
        Index("ix_runs_tenant_status", "tenant_id", "status"),
        CheckConstraint(
            "status IN ('RUNNING','AWAITING_HUMAN','COMPLETED','FAILED')",
            name="ck_runs_status",
        ),
    )

    id: Mapped[str] = mapped_column(String(26), primary_key=True)  # ULID
    tenant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    use_case: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="RUNNING")
    state_blob: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    parent_run_id: Mapped[str | None] = mapped_column(
        String(26), ForeignKey("runs.id"), nullable=True
    )
    final_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    final_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    trace_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    cost_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    workflow_execution_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("workflow_executions.id"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
