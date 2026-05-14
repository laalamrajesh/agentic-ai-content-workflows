"""Add vector_review_points table.

Revision ID: 0004_vector_review_points
Revises: 0003_extend_workflow_executions
Create Date: 2026-05-13 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

from platform_core.shared.constants import PGVECTOR_HNSW_EF_CONSTRUCTION, PGVECTOR_HNSW_M
from platform_core.shared.settings import settings

revision: str = "0004_vector_review_points"
down_revision: str | None = "0003_extend_workflow_executions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "vector_review_points",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("workflow_name", sa.String(128), nullable=False, server_default=""),
        sa.Column("node_name", sa.String(128), nullable=False),
        sa.Column("run_id", sa.String(26), nullable=True),
        sa.Column("doc_id", sa.String(255), nullable=False, server_default="review_point"),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column(
            "metadata",
            sa.dialects.postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("embedding", Vector(settings.EMBEDDING_DIMENSIONS), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_vrp_kind", "vector_review_points", ["tenant_id", "workflow_name", "node_name"])
    op.create_index("ix_vrp_run", "vector_review_points", ["tenant_id", "workflow_name", "run_id"])
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_vrp_embedding_hnsw "
        "ON vector_review_points USING hnsw (embedding vector_cosine_ops) "
        f"WITH (m = {PGVECTOR_HNSW_M}, ef_construction = {PGVECTOR_HNSW_EF_CONSTRUCTION})"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_vrp_embedding_hnsw")
    op.drop_index("ix_vrp_run", table_name="vector_review_points")
    op.drop_index("ix_vrp_kind", table_name="vector_review_points")
    op.drop_table("vector_review_points")
