"""Repository for eval_runs table."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.storage.postgres.models.eval_run_model import EvalRunModel


class EvalRunRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        *,
        tenant_id: str,
        artefact_kind: str,
        eval_set_name: str,
        n_examples: int,
        pass_rate: float | None,
        mean_score: float | None,
        details: dict[str, Any] | None = None,
        model_name: str | None = None,
    ) -> EvalRunModel:
        row = EvalRunModel(
            tenant_id=tenant_id,
            artefact_kind=artefact_kind,
            eval_set_name=eval_set_name,
            n_examples=n_examples,
            pass_rate=pass_rate,
            mean_score=mean_score,
            details=details or {},
            model_name=model_name,
        )
        self._session.add(row)
        await self._session.flush()
        return row

    async def list_for_kind(
        self, *, tenant_id: str, artefact_kind: str, limit: int = 20
    ) -> list[EvalRunModel]:
        stmt = (
            select(EvalRunModel)
            .where(
                EvalRunModel.tenant_id == tenant_id,
                EvalRunModel.artefact_kind == artefact_kind,
            )
            .order_by(EvalRunModel.run_at.desc())
            .limit(limit)
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def latest(
        self, *, tenant_id: str, artefact_kind: str, eval_set_name: str
    ) -> EvalRunModel | None:
        stmt = (
            select(EvalRunModel)
            .where(
                EvalRunModel.tenant_id == tenant_id,
                EvalRunModel.artefact_kind == artefact_kind,
                EvalRunModel.eval_set_name == eval_set_name,
            )
            .order_by(EvalRunModel.run_at.desc())
            .limit(1)
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()
