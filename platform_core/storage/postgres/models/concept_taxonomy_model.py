"""DSA concept taxonomy (e.g. 'arrays', 'binary-search', 'dp')."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from platform_core.storage.postgres.base import Base


class ConceptTaxonomyModel(Base):
    __tablename__ = "concept_taxonomy"

    # Slug is the primary key (e.g. "arrays", "binary-search").
    slug: Mapped[str] = mapped_column(String(128), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    parent_slug: Mapped[str | None] = mapped_column(
        String(128), ForeignKey("concept_taxonomy.slug"), nullable=True
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
