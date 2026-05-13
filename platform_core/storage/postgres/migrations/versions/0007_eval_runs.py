"""Add eval_runs table.

Revision ID: 0007_eval_runs
Revises: 0006_approval_queue
Create Date: 2026-05-13 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007_eval_runs"
down_revision: str | None = "0006_approval_queue"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "eval_runs",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("artefact_kind", sa.String(64), nullable=False),
        sa.Column("eval_set_name", sa.String(128), nullable=False),
        sa.Column("n_examples", sa.Integer, nullable=False, server_default="0"),
        sa.Column("pass_rate", sa.Float, nullable=True),
        sa.Column("mean_score", sa.Float, nullable=True),
        sa.Column(
            "details",
            sa.dialects.postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("model_name", sa.String(128), nullable=True),
        sa.Column(
            "run_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_eval_runs_tenant_kind", "eval_runs", ["tenant_id", "artefact_kind"])


def downgrade() -> None:
    op.drop_index("ix_eval_runs_tenant_kind", table_name="eval_runs")
    op.drop_table("eval_runs")
