"""Add runs table.

Revision ID: 0005_runs
Revises: 0004_vector_review_points
Create Date: 2026-05-13 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_runs"
down_revision: str | None = "0004_vector_review_points"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "runs",
        sa.Column("id", sa.String(26), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("use_case", sa.String(32), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="RUNNING"),
        sa.Column(
            "state_blob",
            sa.dialects.postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("parent_run_id", sa.String(26), sa.ForeignKey("runs.id"), nullable=True),
        sa.Column("final_status", sa.String(32), nullable=True),
        sa.Column("final_error", sa.Text, nullable=True),
        sa.Column("trace_url", sa.Text, nullable=True),
        sa.Column("cost_usd", sa.Float, nullable=False, server_default="0.0"),
        sa.Column(
            "workflow_execution_id",
            sa.dialects.postgresql.UUID(as_uuid=True),
            sa.ForeignKey("workflow_executions.id"),
            nullable=True,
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
            "status IN ('RUNNING','AWAITING_HUMAN','COMPLETED','FAILED')",
            name="ck_runs_status",
        ),
    )
    op.create_index("ix_runs_tenant_status", "runs", ["tenant_id", "status"])
    op.create_index("ix_runs_tenant", "runs", ["tenant_id"])


def downgrade() -> None:
    op.drop_index("ix_runs_tenant", table_name="runs")
    op.drop_index("ix_runs_tenant_status", table_name="runs")
    op.drop_table("runs")
