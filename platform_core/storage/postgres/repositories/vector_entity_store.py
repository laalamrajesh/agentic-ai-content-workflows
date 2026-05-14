"""Generic multi-entity facade over vector_documents.

Each 'kind' of entity (question, artefact, feedback, mistake_pattern,
competitor_question) is stored as rows in the shared ``vector_documents``
table with ``doc_id`` = the kind literal. Entity identity is
``doc_metadata->>'ulid'``.

Uniqueness is enforced at the application level (delete-then-insert) so
many rows can share the same ``doc_id``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.shared.settings import settings
from platform_core.storage.postgres.models.vector_document_model import VectorDocumentModel


@dataclass
class VectorEntity:
    """Hydrated entity returned by VectorEntityStore operations."""

    ulid: str
    content: str
    metadata: dict[str, Any]
    embedding: list[float] | None = field(default=None, repr=False)
    score: float | None = None


def _to_entity(row: VectorDocumentModel, score: float | None = None) -> VectorEntity:
    meta = dict(row.doc_metadata or {})
    return VectorEntity(
        ulid=meta.get("ulid", ""),
        content=row.content,
        metadata=meta,
        embedding=None,  # avoid shipping embedding vectors back to callers by default
        score=score,
    )


def _zero_vector() -> list[float]:
    return [0.0] * settings.EMBEDDING_DIMENSIONS


class VectorEntityStore:
    """Tenant + workflow scoped store for a single entity kind.

    ``doc_id`` is the kind literal:
        "question" | "artefact" | "feedback" | "mistake_pattern" | "competitor_question"
    """

    def __init__(
        self,
        session: AsyncSession,
        *,
        tenant_id: str,
        workflow_name: str,
        doc_id: str,
    ) -> None:
        self._session = session
        self._tenant_id = tenant_id
        self._workflow_name = workflow_name
        self._doc_id = doc_id

    async def upsert(
        self,
        *,
        ulid: str,
        content: str,
        embedding: list[float] | None,
        metadata: dict[str, Any],
    ) -> VectorEntity:
        """Delete any existing row with the same ULID, then insert fresh."""
        await self._session.execute(
            delete(VectorDocumentModel).where(
                VectorDocumentModel.tenant_id == self._tenant_id,
                VectorDocumentModel.workflow_name == self._workflow_name,
                VectorDocumentModel.doc_id == self._doc_id,
                VectorDocumentModel.doc_metadata["ulid"].astext == ulid,
            )
        )
        full_meta = {**(metadata or {}), "ulid": ulid}
        row = VectorDocumentModel(
            tenant_id=self._tenant_id,
            workflow_name=self._workflow_name,
            doc_id=self._doc_id,
            content=content,
            embedding=embedding if embedding is not None else _zero_vector(),
            doc_metadata=full_meta,
        )
        self._session.add(row)
        await self._session.flush()
        return _to_entity(row)

    async def get(self, *, ulid: str) -> VectorEntity | None:
        stmt = select(VectorDocumentModel).where(
            VectorDocumentModel.tenant_id == self._tenant_id,
            VectorDocumentModel.workflow_name == self._workflow_name,
            VectorDocumentModel.doc_id == self._doc_id,
            VectorDocumentModel.doc_metadata["ulid"].astext == ulid,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        return _to_entity(row) if row else None

    async def list(
        self,
        *,
        where: dict[str, str] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[VectorEntity]:
        stmt = (
            select(VectorDocumentModel)
            .where(
                VectorDocumentModel.tenant_id == self._tenant_id,
                VectorDocumentModel.workflow_name == self._workflow_name,
                VectorDocumentModel.doc_id == self._doc_id,
            )
            .order_by(VectorDocumentModel.id.desc())
            .limit(limit)
            .offset(offset)
        )
        for key, val in (where or {}).items():
            stmt = stmt.where(VectorDocumentModel.doc_metadata[key].astext == str(val))
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_entity(r) for r in rows]

    async def search(
        self,
        *,
        query_embedding: list[float],
        where: dict[str, str] | None = None,
        k: int = 5,
    ) -> list[VectorEntity]:
        """Cosine-similarity search for this entity kind."""
        distance = VectorDocumentModel.embedding.cosine_distance(query_embedding)
        stmt = (
            select(VectorDocumentModel, distance.label("d"))
            .where(
                VectorDocumentModel.tenant_id == self._tenant_id,
                VectorDocumentModel.workflow_name == self._workflow_name,
                VectorDocumentModel.doc_id == self._doc_id,
            )
            .order_by("d")
            .limit(k)
        )
        for key, val in (where or {}).items():
            stmt = stmt.where(VectorDocumentModel.doc_metadata[key].astext == str(val))
        rows = (await self._session.execute(stmt)).all()
        return [
            _to_entity(row[0], score=max(0.0, 1.0 - float(row[1]) / 2.0))
            for row in rows
        ]

    async def delete(self, *, ulid: str) -> None:
        await self._session.execute(
            delete(VectorDocumentModel).where(
                VectorDocumentModel.tenant_id == self._tenant_id,
                VectorDocumentModel.workflow_name == self._workflow_name,
                VectorDocumentModel.doc_id == self._doc_id,
                VectorDocumentModel.doc_metadata["ulid"].astext == ulid,
            )
        )
