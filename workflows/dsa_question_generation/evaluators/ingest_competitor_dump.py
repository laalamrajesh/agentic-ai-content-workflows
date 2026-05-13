#!/usr/bin/env python3
"""Ingest competitor questions from a JSONL dump."""
from __future__ import annotations
import asyncio
import json
import click
from pathlib import Path

WORKFLOW_NAME = "dsa_question_generation"

@click.command()
@click.option("--tenant-id", required=True, envvar="TENANT_ID")
@click.option("--file", "infile", required=True, type=click.Path(exists=True))
@click.option("--platform", required=True)
@click.option("--dry-run", is_flag=True, default=False)
def main(tenant_id: str, infile: str, platform: str, dry_run: bool) -> None:
    asyncio.run(_run(tenant_id=tenant_id, infile=Path(infile), platform=platform, dry_run=dry_run))

async def _run(*, tenant_id: str, infile: Path, platform: str, dry_run: bool) -> None:
    from platform_core.storage.postgres.session import session_scope
    from platform_core.storage.postgres.repositories.vector_entity_store import VectorEntityStore
    from platform_core.memory.embeddings.embedding_service import EmbeddingService
    import ulid as _ulid
    svc = EmbeddingService()
    count = 0
    for line in infile.read_text().strip().splitlines():
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        title = str(rec.get("title",""))
        content = str(rec.get("body_md","") or rec.get("content","") or "")
        if not (title or content):
            continue
        if dry_run:
            click.echo(f"[dry-run] Would ingest competitor: {platform}/{title[:50]}")
            continue
        try:
            emb = await svc.embed_one(f"{title}\n\n{content[:500]}")
        except Exception:
            emb = None
        async with session_scope() as session:
            store = VectorEntityStore(session, tenant_id=tenant_id, workflow_name=WORKFLOW_NAME, doc_id="competitor_question")
            await store.upsert(
                ulid=str(_ulid.new()),
                content=content or title,
                embedding=emb,
                metadata={"title": title, "platform": platform, **rec},
            )
            await session.commit()
        count += 1
    click.echo(f"Ingested {count} competitor questions from {platform}.")

if __name__ == "__main__":
    main()
