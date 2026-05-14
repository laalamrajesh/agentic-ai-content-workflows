"""Add HITL columns to workflow_executions and expand status check constraint.

Revision ID: 0003_extend_workflow_executions
Revises: 0002_relax_vector_documents
Create Date: 2026-05-13 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_extend_workflow_executions"
down_revision: str | None = "0002_relax_vector_documents"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "workflow_executions",
        sa.Column(
            "state_blob",
            sa.dialects.postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
    )
    op.add_column(
        "workflow_executions",
        sa.Column("gate_payload", sa.dialects.postgresql.JSONB, nullable=True),
    )
    op.add_column(
        "workflow_executions",
        sa.Column("last_resume_payload", sa.dialects.postgresql.JSONB, nullable=True),
    )
    # Expand the status check constraint to include 'awaiting_human'.
    op.drop_constraint(
        "ck_workflow_executions_status", "workflow_executions", type_="check"
    )
    op.create_check_constraint(
        "ck_workflow_executions_status",
        "workflow_executions",
        "status IN ('queued', 'running', 'awaiting_human', 'succeeded', 'failed')",
    )
    # Also widen the status column from String(16) to String(32) to accommodate
    # 'awaiting_human' (14 chars).
    op.alter_column(
        "workflow_executions",
        "status",
        existing_type=sa.String(16),
        type_=sa.String(32),
    )


def downgrade() -> None:
    op.alter_column(
        "workflow_executions",
        "status",
        existing_type=sa.String(32),
        type_=sa.String(16),
    )
    op.drop_constraint(
        "ck_workflow_executions_status", "workflow_executions", type_="check"
    )
    op.create_check_constraint(
        "ck_workflow_executions_status",
        "workflow_executions",
        "status IN ('queued', 'running', 'succeeded', 'failed')",
    )
    op.drop_column("workflow_executions", "last_resume_payload")
    op.drop_column("workflow_executions", "gate_payload")
    op.drop_column("workflow_executions", "state_blob")
