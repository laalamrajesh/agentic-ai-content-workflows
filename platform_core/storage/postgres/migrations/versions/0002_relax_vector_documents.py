"""Relax vector_documents unique constraint for multi-kind storage.

Revision ID: 0002_relax_vector_documents
Revises: 0001_initial
Create Date: 2026-05-13 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0002_relax_vector_documents"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Drop the existing unique constraint that prevented multiple rows with the same doc_id.
    # After this migration, (tenant_id, workflow_name, doc_id) is a non-unique index.
    op.drop_constraint(
        "uq_vector_documents_tenant_workflow_docid",
        "vector_documents",
        type_="unique",
    )

    # Add a regular btree index on (tenant_id, workflow_name, doc_id) for kind-filtered queries.
    op.create_index(
        "ix_vector_documents_kind",
        "vector_documents",
        ["tenant_id", "workflow_name", "doc_id"],
    )

    # JSONB expression indexes for per-entity ULID lookup and cross-entity links.
    op.execute(
        "CREATE INDEX ix_vector_documents_meta_ulid "
        "ON vector_documents ((doc_metadata->>'ulid'))"
    )
    op.execute(
        "CREATE INDEX ix_vector_documents_meta_question_id "
        "ON vector_documents ((doc_metadata->>'question_id'))"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_vector_documents_meta_question_id")
    op.execute("DROP INDEX IF EXISTS ix_vector_documents_meta_ulid")
    op.drop_index("ix_vector_documents_kind", table_name="vector_documents")
    op.create_unique_constraint(
        "uq_vector_documents_tenant_workflow_docid",
        "vector_documents",
        ["tenant_id", "workflow_name", "doc_id"],
    )
