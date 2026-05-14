"""M2M mapping between competitor questions (in vector_documents) and concept taxonomy."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from platform_core.storage.postgres.base import Base


class CompetitorConceptMapModel(Base):
    __tablename__ = "competitor_concept_map"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "competitor_question_ulid",
            "concept_slug",
            name="uq_competitor_concept_map",
        ),
        Index("ix_ccm_tenant_concept", "tenant_id", "concept_slug"),
        Index("ix_ccm_tenant_cq", "tenant_id", "competitor_question_ulid"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    # Soft pointer to vector_documents row WHERE doc_id='competitor_question'
    competitor_question_ulid: Mapped[str] = mapped_column(String(26), nullable=False)
    concept_slug: Mapped[str] = mapped_column(
        String(128), ForeignKey("concept_taxonomy.slug"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
