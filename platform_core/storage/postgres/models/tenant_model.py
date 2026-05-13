"""Tenant model. Root entity for all multi-tenant data."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from platform_core.storage.postgres.base import Base


class TenantModel(Base):
    __tablename__ = "tenants"

    # ``id`` is a human-readable slug (e.g. "acme") rather than a UUID so it
    # can appear in API requests and SQS messages without requiring a
    # separate slug column.
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
