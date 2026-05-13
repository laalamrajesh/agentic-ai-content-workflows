"""Skill model. Markdown documents merged into LLM context per PRD section 2.5."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from platform_core.storage.postgres.base import Base


class SkillModel(Base):
    __tablename__ = "skills"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "workflow_name",
            "agent_name",
            "key",
            name="uq_skills_tenant_workflow_agent_key",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    workflow_name: Mapped[str] = mapped_column(String(128), nullable=False)
    agent_name: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    key: Mapped[str] = mapped_column(String(128), nullable=False)
    content_md: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
