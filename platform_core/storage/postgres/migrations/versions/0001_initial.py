"""initial schema with pgvector

Revision ID: 0001_initial
Revises:
Create Date: 2026-05-12 00:00:00.000000

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

from platform_core.shared.constants import (
    PGVECTOR_HNSW_EF_CONSTRUCTION,
    PGVECTOR_HNSW_M,
)
from platform_core.shared.settings import settings

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # pgvector extension must exist before the vector column type is used.
    op.execute('CREATE EXTENSION IF NOT EXISTS "vector"')

    op.create_table(
        "tenants",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    op.create_table(
        "prompts",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("workflow_name", sa.String(128), nullable=False),
        sa.Column("agent_name", sa.String(128), nullable=False, server_default=""),
        sa.Column("key", sa.String(128), nullable=False),
        sa.Column("version", sa.BigInteger, nullable=False, server_default="1"),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "workflow_name",
            "agent_name",
            "key",
            "version",
            name="uq_prompts_tenant_workflow_agent_key_version",
        ),
    )
    op.create_index(
        "ix_prompts_lookup",
        "prompts",
        ["tenant_id", "workflow_name", "agent_name", "key"],
    )

    op.create_table(
        "skills",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("workflow_name", sa.String(128), nullable=False),
        sa.Column("agent_name", sa.String(128), nullable=False, server_default=""),
        sa.Column("key", sa.String(128), nullable=False),
        sa.Column("content_md", sa.Text, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "workflow_name",
            "agent_name",
            "key",
            name="uq_skills_tenant_workflow_agent_key",
        ),
    )

    op.create_table(
        "agent_configs",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("workflow_name", sa.String(128), nullable=False),
        sa.Column("agent_name", sa.String(128), nullable=False),
        sa.Column(
            "model_config",
            sa.dialects.postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "dspy_config",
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
        sa.UniqueConstraint(
            "tenant_id",
            "workflow_name",
            "agent_name",
            name="uq_agent_configs_tenant_workflow_agent",
        ),
    )

    op.create_table(
        "mcp_configs",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("workflow_name", sa.String(128), nullable=False),
        sa.Column("agent_name", sa.String(128), nullable=False, server_default=""),
        sa.Column("server_name", sa.String(128), nullable=False),
        sa.Column("transport", sa.String(16), nullable=False, server_default="stdio"),
        sa.Column(
            "config",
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
        sa.UniqueConstraint(
            "tenant_id",
            "workflow_name",
            "agent_name",
            "server_name",
            name="uq_mcp_configs_tenant_workflow_agent_server",
        ),
    )

    op.create_table(
        "evaluation_sets",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("entity_type", sa.String(16), nullable=False),
        sa.Column("entity_name", sa.String(128), nullable=False),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column(
            "dataset",
            sa.dialects.postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "entity_type",
            "entity_name",
            "name",
            name="uq_evaluation_sets_tenant_entity_name",
        ),
        sa.CheckConstraint(
            "entity_type IN ('workflow', 'agent')",
            name="ck_evaluation_sets_entity_type",
        ),
    )

    op.create_table(
        "evaluations",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "evaluation_set_id",
            sa.BigInteger,
            sa.ForeignKey("evaluation_sets.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("score", sa.Float, nullable=True),
        sa.Column(
            "details",
            sa.dialects.postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "run_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    op.create_table(
        "workflow_executions",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("workflow_name", sa.String(128), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="queued"),
        sa.Column(
            "input",
            sa.dialects.postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("output", sa.dialects.postgresql.JSONB, nullable=True),
        sa.Column("error", sa.Text, nullable=True),
        sa.Column("langfuse_trace_id", sa.String(128), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('queued', 'running', 'succeeded', 'failed')",
            name="ck_workflow_executions_status",
        ),
    )
    op.create_index(
        "ix_workflow_executions_tenant_status",
        "workflow_executions",
        ["tenant_id", "status"],
    )

    op.create_table(
        "vector_documents",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "tenant_id",
            sa.String(64),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("workflow_name", sa.String(128), nullable=False, server_default=""),
        sa.Column("doc_id", sa.String(255), nullable=False),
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
        sa.UniqueConstraint(
            "tenant_id",
            "workflow_name",
            "doc_id",
            name="uq_vector_documents_tenant_workflow_docid",
        ),
    )
    op.create_index(
        "ix_vector_documents_tenant_workflow",
        "vector_documents",
        ["tenant_id", "workflow_name"],
    )
    # HNSW index on the cosine-distance opclass for efficient similarity search.
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_vector_documents_embedding_hnsw "
        "ON vector_documents USING hnsw (embedding vector_cosine_ops) "
        f"WITH (m = {PGVECTOR_HNSW_M}, ef_construction = {PGVECTOR_HNSW_EF_CONSTRUCTION})"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_vector_documents_embedding_hnsw")
    op.drop_index("ix_vector_documents_tenant_workflow", table_name="vector_documents")
    op.drop_table("vector_documents")

    op.drop_index("ix_workflow_executions_tenant_status", table_name="workflow_executions")
    op.drop_table("workflow_executions")

    op.drop_table("evaluations")
    op.drop_table("evaluation_sets")
    op.drop_table("mcp_configs")
    op.drop_table("agent_configs")
    op.drop_table("skills")

    op.drop_index("ix_prompts_lookup", table_name="prompts")
    op.drop_table("prompts")

    op.drop_table("tenants")
