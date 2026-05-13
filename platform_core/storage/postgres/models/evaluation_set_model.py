"""Evaluation dataset model. Supports workflow-level and agent-level evaluation."""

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

from platform_core.shared.enums import EvaluationEntityType
from platform_core.storage.postgres.base import Base


class EvaluationSetModel(Base):
    __tablename__ = "evaluation_sets"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "entity_type",
            "entity_name",
            "name",
            name="uq_evaluation_sets_tenant_entity_name",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    # PRD section 10: only "workflow" and "agent" are supported.
    entity_type: Mapped[str] = mapped_column(String(16), nullable=False)
    entity_name: Mapped[str] = mapped_column(String(128), nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    # List of {input, expected_output, metadata} dictionaries.
    dataset: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    @staticmethod
    def valid_entity_types() -> tuple[str, ...]:
        return tuple(t.value for t in EvaluationEntityType)
