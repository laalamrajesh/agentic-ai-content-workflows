"""Repositories for evaluation sets and runs."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.shared.enums import EvaluationEntityType
from platform_core.storage.postgres.models.evaluation_model import EvaluationModel
from platform_core.storage.postgres.models.evaluation_set_model import EvaluationSetModel


class EvaluationRepository:
    """Combines evaluation set lookup and run persistence behind one facade.

    Kept as a single repo because the two tables are always used together
    by callers (workflows or agents fetching their dataset, then writing a
    run).
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_set(
        self,
        *,
        tenant_id: str,
        entity_type: EvaluationEntityType | str,
        entity_name: str,
        name: str,
    ) -> EvaluationSetModel | None:
        entity_type_value = (
            entity_type.value if isinstance(entity_type, EvaluationEntityType) else entity_type
        )
        stmt = select(EvaluationSetModel).where(
            EvaluationSetModel.tenant_id == tenant_id,
            EvaluationSetModel.entity_type == entity_type_value,
            EvaluationSetModel.entity_name == entity_name,
            EvaluationSetModel.name == name,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def record_run(
        self,
        *,
        tenant_id: str,
        evaluation_set_id: int,
        score: float | None,
        details: dict[str, Any],
    ) -> EvaluationModel:
        run = EvaluationModel(
            tenant_id=tenant_id,
            evaluation_set_id=evaluation_set_id,
            score=score,
            details=details,
        )
        self._session.add(run)
        await self._session.flush()
        return run
