"""Evaluation run results."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    DateTime,
    Float,
    ForeignKey,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from platform_core.storage.postgres.base import Base


class EvaluationModel(Base):
    __tablename__ = "evaluations"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    evaluation_set_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("evaluation_sets.id", ondelete="CASCADE"),
        nullable=False,
    )
    # Aggregate score in [0, 1] when applicable; nullable because some
    # evaluation strategies report only per-row details.
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    # Per-row outputs/judgments and metric breakdowns.
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    run_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
