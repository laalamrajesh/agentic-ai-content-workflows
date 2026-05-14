"""Review point table: one row per artefact review attempt.

Stores the review content (snapshot_md + critique) as a vector-searchable
document, with extra ``node_name`` and ``run_id`` columns so:
- The run-detail API can list all review points for a run by ``run_id``.
- The rubric-history RAG helper can search prior reviews by ``node_name``.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from platform_core.shared.settings import settings
from platform_core.storage.postgres.base import Base


class VectorReviewPointModel(Base):
    """One row per review attempt, embedding the snapshot content."""

    __tablename__ = "vector_review_points"
    __table_args__ = (
        Index("ix_vrp_kind", "tenant_id", "workflow_name", "node_name"),
        Index("ix_vrp_run", "tenant_id", "workflow_name", "run_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    workflow_name: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    # The artefact kind / agent name that produced this review point
    # (e.g. "description", "solution", "mcq").
    node_name: Mapped[str] = mapped_column(String(128), nullable=False)
    run_id: Mapped[str | None] = mapped_column(String(26), nullable=True)
    doc_id: Mapped[str] = mapped_column(
        String(255), nullable=False, default="review_point"
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    doc_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, default=dict
    )
    embedding: Mapped[list[float]] = mapped_column(
        Vector(settings.EMBEDDING_DIMENSIONS), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
