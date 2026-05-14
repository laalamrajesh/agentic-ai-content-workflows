"""Add approval_queue table.

Revision ID: 0006_approval_queue
Revises: 0005_runs
Create Date: 2026-05-13 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_approval_queue"
down_revision: str | None = "0005_runs"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "approval_queue",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("run_id", sa.String(26), nullable=False),
        sa.Column("artefact_kind", sa.String(64), nullable=False),
        sa.Column("artefact_ulid", sa.String(26), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="PENDING"),
        sa.Column("reviewer_id", sa.String(128), nullable=True),
        sa.Column("reviewer_notes", sa.Text, nullable=True),
        sa.Column(
            "payload",
            sa.dialects.postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('PENDING','APPROVED','REJECTED','ESCALATED')",
            name="ck_aq_status",
        ),
    )
    op.create_index("ix_aq_tenant_status", "approval_queue", ["tenant_id", "status"])


def downgrade() -> None:
    op.drop_index("ix_aq_tenant_status", table_name="approval_queue")
    op.drop_table("approval_queue")
