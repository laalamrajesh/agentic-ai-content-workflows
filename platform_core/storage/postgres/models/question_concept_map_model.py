"""M2M mapping between questions (in vector_documents) and concept taxonomy slugs.

Uses a soft pointer (question_ulid) to vector_documents.metadata->>'ulid'
because vector_documents is a polymorphic table (no stable FK target).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from platform_core.storage.postgres.base import Base


class QuestionConceptMapModel(Base):
    __tablename__ = "question_concept_map"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "question_ulid",
            "concept_slug",
            name="uq_question_concept_map",
        ),
        Index("ix_qcm_tenant_concept", "tenant_id", "concept_slug"),
        Index("ix_qcm_tenant_question", "tenant_id", "question_ulid"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    # Soft pointer to vector_documents row WHERE doc_id='question'
    # AND metadata->>'ulid' = question_ulid.
    question_ulid: Mapped[str] = mapped_column(String(26), nullable=False)
    concept_slug: Mapped[str] = mapped_column(
        String(128), ForeignKey("concept_taxonomy.slug"), nullable=False
    )
    weight: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
