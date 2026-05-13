"""pgvector-backed document store, scoped to (tenant_id, workflow_name)."""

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
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from platform_core.shared.settings import settings
from platform_core.storage.postgres.base import Base


class VectorDocumentModel(Base):
    """A single chunk of indexed content with its embedding.

    The embedding column dimension matches ``settings.EMBEDDING_DIMENSIONS``
    at table-creation time. Switching embedding models with a different
    dimensionality requires a migration.
    """

    __tablename__ = "vector_documents"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "workflow_name",
            "doc_id",
            name="uq_vector_documents_tenant_workflow_docid",
        ),
        Index(
            "ix_vector_documents_tenant_workflow",
            "tenant_id",
            "workflow_name",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    # Scoping to a workflow is optional: stored as empty string for
    # tenant-wide knowledge bases.
    workflow_name: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    doc_id: Mapped[str] = mapped_column(String(255), nullable=False)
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
