"""Add concept_coverage view.

Revision ID: 0009_concept_coverage_view
Revises: 0008_concept_taxonomy_and_maps
Create Date: 2026-05-13 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0009_concept_coverage_view"
down_revision: str | None = "0008_concept_taxonomy_and_maps"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE OR REPLACE VIEW concept_coverage AS
        SELECT
            ct.tenant_id,
            ct.slug,
            ct.display_name,
            ct.parent_slug,
            COUNT(DISTINCT qcm.question_ulid) AS question_count
        FROM concept_taxonomy ct
        LEFT JOIN question_concept_map qcm
            ON qcm.concept_slug = ct.slug
            AND qcm.tenant_id = ct.tenant_id
        GROUP BY ct.tenant_id, ct.slug, ct.display_name, ct.parent_slug
        """
    )


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS concept_coverage")
