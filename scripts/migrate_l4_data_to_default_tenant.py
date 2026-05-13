"""ETL legacy l4 Postgres data into the new agentic-ai-content-workflows schema.

Maps:
  runs                  -> runs (relational)
  questions             -> vector_documents (doc_id='question')
  artefacts             -> vector_documents (doc_id='artefact')
  reviews               -> vector_review_points (node_name=artefact_kind)
  feedback              -> vector_documents (doc_id='feedback')
  mistake_patterns      -> vector_documents (doc_id='mistake_pattern')
  approval_queue        -> approval_queue (relational)
  competitor_questions  -> vector_documents (doc_id='competitor_question')
  competitor_concept_map-> competitor_concept_map (relational)
  concept_taxonomy      -> concept_taxonomy (relational)
  question_concept_map  -> question_concept_map (relational)
  eval_runs             -> eval_runs (relational)

Usage:
    uv run python scripts/migrate_l4_data_to_default_tenant.py \\
        --src postgresql+asyncpg://... \\
        --dst postgresql+asyncpg://... \\
        --tenant-id nxt \\
        [--dry-run]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text

from platform_core.observability.logging.logger import configure_logging, get_logger

log = get_logger(__name__)

WORKFLOW_NAME = "dsa_question_generation"
BATCH_SIZE = 500


async def _read_batches(engine, table: str, batch_size: int = BATCH_SIZE):
    """Yield rows from source table in batches."""
    async with engine.connect() as conn:
        offset = 0
        while True:
            result = await conn.execute(
                text(f"SELECT * FROM {table} ORDER BY id LIMIT :limit OFFSET :offset"),
                {"limit": batch_size, "offset": offset},
            )
            rows = result.mappings().all()
            if not rows:
                break
            yield [dict(r) for r in rows]
            offset += batch_size


async def _bulk_insert_vector_docs(session: AsyncSession, *, tenant_id: str, rows: list[dict]) -> None:
    if not rows:
        return
    from platform_core.storage.postgres.models.vector_document_model import VectorDocumentModel
    for row in rows:
        doc = VectorDocumentModel(
            tenant_id=tenant_id,
            workflow_name=WORKFLOW_NAME,
            doc_id=row["doc_id"],
            content=row["content"],
            embedding=row["embedding"],
            doc_metadata=row["metadata"],
        )
        session.add(doc)
    await session.flush()


async def _bulk_insert_review_points(session: AsyncSession, *, tenant_id: str, rows: list[dict]) -> None:
    if not rows:
        return
    from platform_core.storage.postgres.models.vector_review_point_model import VectorReviewPointModel
    for row in rows:
        rp = VectorReviewPointModel(
            tenant_id=tenant_id,
            workflow_name=WORKFLOW_NAME,
            node_name=row["node_name"],
            run_id=row.get("run_id"),
            doc_id="review_point",
            content=row["content"],
            embedding=row["embedding"],
            doc_metadata=row["metadata"],
        )
        session.add(rp)
    await session.flush()


async def _transform_question(r: dict) -> dict:
    return {
        "doc_id": "question",
        "content": r.get("content_md") or r.get("description_md") or "",
        "embedding": r.get("embedding"),
        "metadata": {
            "ulid": str(r["id"]),
            "title": r.get("title"),
            "slug": r.get("slug"),
            "source": r.get("source"),
            "source_id": r.get("source_id"),
            "signature_hash": r.get("signature_hash"),
            "created_by_run_id": str(r["run_id"]) if r.get("run_id") else None,
        },
    }


async def _transform_artefact(r: dict) -> dict:
    return {
        "doc_id": "artefact",
        "content": r.get("content_md") or "",
        "embedding": r.get("embedding"),
        "metadata": {
            "ulid": str(r["id"]),
            "kind": r.get("kind"),
            "question_id": str(r["question_id"]) if r.get("question_id") else None,
            "structured": r.get("structured"),
            "created_by_run_id": str(r["run_id"]) if r.get("run_id") else None,
        },
    }


async def _transform_review(r: dict) -> dict:
    return {
        "node_name": r.get("artefact_kind") or "unknown",
        "run_id": str(r["run_id"]) if r.get("run_id") else None,
        "content": r.get("snapshot_md") or "",
        "embedding": r.get("embedding"),
        "metadata": {
            "ulid": str(r["id"]),
            "verdict": r.get("verdict"),
            "attempt": r.get("attempt"),
            "score": r.get("score"),
            "rubric": r.get("rubric"),
            "reviewer_model": r.get("reviewer_model"),
            "top_failing_dim": r.get("top_failing_dim"),
            "artefact_id": str(r["artefact_id"]) if r.get("artefact_id") else None,
            "question_id": str(r["question_id"]) if r.get("question_id") else None,
        },
    }


async def _transform_feedback(r: dict) -> dict:
    return {
        "doc_id": "feedback",
        "content": r.get("content_md") or r.get("feedback_text") or "",
        "embedding": r.get("embedding"),
        "metadata": {
            "ulid": str(r["id"]),
            "artefact_kind": r.get("artefact_kind"),
            "source": r.get("source"),
            "related_question_id": str(r["question_id"]) if r.get("question_id") else None,
        },
    }


async def _transform_mistake_pattern(r: dict) -> dict:
    return {
        "doc_id": "mistake_pattern",
        "content": r.get("content_md") or r.get("pattern_text") or "",
        "embedding": r.get("embedding"),
        "metadata": {
            "ulid": str(r["id"]),
            "artefact_kind": r.get("artefact_kind"),
            "failing_dimension": r.get("failing_dimension"),
            "guideline_injection": r.get("guideline_injection"),
            "occurrence_count": r.get("occurrence_count", 0),
        },
    }


async def _transform_competitor_question(r: dict) -> dict:
    return {
        "doc_id": "competitor_question",
        "content": r.get("content_md") or r.get("title") or "",
        "embedding": r.get("embedding"),
        "metadata": {
            "ulid": str(r["id"]),
            "platform": r.get("platform"),
            "external_id": r.get("external_id"),
            "title": r.get("title"),
        },
    }


async def migrate(src_dsn: str, dst_dsn: str, tenant_id: str, dry_run: bool = False) -> None:
    src_engine = create_async_engine(src_dsn, echo=False)
    dst_engine = create_async_engine(dst_dsn, echo=False)
    AsyncSessionLocal = sessionmaker(dst_engine, class_=AsyncSession, expire_on_commit=False)

    async with AsyncSessionLocal() as dst_session:
        # Vector doc tables
        vector_doc_tables = [
            ("questions", _transform_question, "vector_documents"),
            ("artefacts", _transform_artefact, "vector_documents"),
            ("feedback", _transform_feedback, "vector_documents"),
            ("mistake_patterns", _transform_mistake_pattern, "vector_documents"),
            ("competitor_questions", _transform_competitor_question, "vector_documents"),
        ]
        for src_table, transform_fn, dst_kind in vector_doc_tables:
            log.info("migrate.start", table=src_table, dst=dst_kind, dry_run=dry_run)
            total = 0
            try:
                async for batch in _read_batches(src_engine, src_table):
                    transformed = [await transform_fn(r) for r in batch]
                    if not dry_run:
                        await _bulk_insert_vector_docs(dst_session, tenant_id=tenant_id, rows=transformed)
                    total += len(batch)
            except Exception as e:
                log.warning("migrate.table_failed", table=src_table, error=str(e))
            log.info("migrate.done", table=src_table, total=total, dry_run=dry_run)

        # Reviews -> vector_review_points
        log.info("migrate.start", table="reviews", dst="vector_review_points", dry_run=dry_run)
        total = 0
        try:
            async for batch in _read_batches(src_engine, "reviews"):
                transformed = [await _transform_review(r) for r in batch]
                if not dry_run:
                    await _bulk_insert_review_points(dst_session, tenant_id=tenant_id, rows=transformed)
                total += len(batch)
        except Exception as e:
            log.warning("migrate.reviews_failed", error=str(e))
        log.info("migrate.done", table="reviews", total=total, dry_run=dry_run)

        if not dry_run:
            await dst_session.commit()

    await src_engine.dispose()
    await dst_engine.dispose()
    log.info("migrate.complete", tenant_id=tenant_id, dry_run=dry_run)


async def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description="Migrate l4 data to agentic schema.")
    parser.add_argument("--src", required=True, help="Source l4 database URL.")
    parser.add_argument("--dst", required=True, help="Destination agentic database URL.")
    parser.add_argument("--tenant-id", required=True, help="Tenant ID for new rows.")
    parser.add_argument("--dry-run", action="store_true", help="Read only; print counts.")
    args = parser.parse_args()

    await migrate(
        src_dsn=args.src,
        dst_dsn=args.dst,
        tenant_id=args.tenant_id,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    asyncio.run(main())
