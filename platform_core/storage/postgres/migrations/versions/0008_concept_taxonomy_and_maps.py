"""Add concept_taxonomy, question_concept_map, competitor_concept_map tables.

Revision ID: 0008_concept_taxonomy_and_maps
Revises: 0007_eval_runs
Create Date: 2026-05-13 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008_concept_taxonomy_and_maps"
down_revision: str | None = "0007_eval_runs"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "concept_taxonomy",
        sa.Column("slug", sa.String(128), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("display_name", sa.String(255), nullable=False),
        sa.Column(
            "parent_slug",
            sa.String(128),
            sa.ForeignKey("concept_taxonomy.slug"),
            nullable=True,
        ),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_concept_taxonomy_tenant", "concept_taxonomy", ["tenant_id"])

    op.create_table(
        "question_concept_map",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("question_ulid", sa.String(26), nullable=False),
        sa.Column(
            "concept_slug",
            sa.String(128),
            sa.ForeignKey("concept_taxonomy.slug"),
            nullable=False,
        ),
        sa.Column("weight", sa.Float, nullable=False, server_default="1.0"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "tenant_id", "question_ulid", "concept_slug", name="uq_question_concept_map"
        ),
    )
    op.create_index("ix_qcm_tenant_concept", "question_concept_map", ["tenant_id", "concept_slug"])
    op.create_index("ix_qcm_tenant_question", "question_concept_map", ["tenant_id", "question_ulid"])

    op.create_table(
        "competitor_concept_map",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("competitor_question_ulid", sa.String(26), nullable=False),
        sa.Column(
            "concept_slug",
            sa.String(128),
            sa.ForeignKey("concept_taxonomy.slug"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "competitor_question_ulid",
            "concept_slug",
            name="uq_competitor_concept_map",
        ),
    )
    op.create_index("ix_ccm_tenant_concept", "competitor_concept_map", ["tenant_id", "concept_slug"])
    op.create_index("ix_ccm_tenant_cq", "competitor_concept_map", ["tenant_id", "competitor_question_ulid"])


def downgrade() -> None:
    op.drop_index("ix_ccm_tenant_cq", table_name="competitor_concept_map")
    op.drop_index("ix_ccm_tenant_concept", table_name="competitor_concept_map")
    op.drop_table("competitor_concept_map")
    op.drop_index("ix_qcm_tenant_question", table_name="question_concept_map")
    op.drop_index("ix_qcm_tenant_concept", table_name="question_concept_map")
    op.drop_table("question_concept_map")
    op.drop_index("ix_concept_taxonomy_tenant", table_name="concept_taxonomy")
    op.drop_table("concept_taxonomy")
