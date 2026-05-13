"""Offline evaluator for ``workflow_one``.

Loads a workflow-level evaluation set (``entity_type='workflow'``,
``entity_name='workflow_one'``) and runs each example through the
workflow, scoring the output with :class:`SimilarityEvaluator`.

This is meant to be run from a script or notebook, not from the live
execution path:

.. code-block:: python

    async with session_scope() as session:
        result = await evaluate_workflow_one(
            session=session,
            tenant_id="acme",
            evaluation_set_name="smoke_v1",
        )
        print(result)
"""

from __future__ import annotations

from typing import Any

import dspy
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.shared.enums import EvaluationEntityType
from platform_core.shared.exceptions import ConfigurationError
from platform_core.shared.utils import new_execution_id
from platform_core.storage.postgres.repositories.evaluation_repository import (
    EvaluationRepository,
)
from workflows.workflow_one.dspy.evaluators.similarity_evaluator import (
    SimilarityEvaluator,
)


async def evaluate_workflow_one(
    *,
    session: AsyncSession,
    tenant_id: str,
    evaluation_set_name: str,
) -> dict[str, Any]:
    repo = EvaluationRepository(session)
    eval_set = await repo.get_set(
        tenant_id=tenant_id,
        entity_type=EvaluationEntityType.WORKFLOW,
        entity_name="workflow_one",
        name=evaluation_set_name,
    )
    if eval_set is None:
        raise ConfigurationError(
            f"evaluation set not found: tenant={tenant_id} workflow=workflow_one "
            f"name={evaluation_set_name}"
        )

    # NOTE: This evaluator runs the workflow's *judge* DSPy module against
    # pre-recorded expected/actual pairs in the dataset rows. A full
    # eval harness that re-runs the live workflow per row is left to the
    # team owning the workflow; the platform deliberately does not enforce
    # an evaluation contract beyond providing storage.
    judge = SimilarityEvaluator()
    scores: list[float] = []
    per_row: list[dict[str, Any]] = []
    for row in eval_set.dataset or []:
        expected = str(row.get("expected_output", ""))
        actual = str(row.get("actual_output", ""))
        with dspy.context(lm=dspy.settings.lm):  # use whatever LM is configured at call time
            prediction = judge(expected=expected, actual=actual)
        score = float(prediction.score)
        scores.append(score)
        per_row.append(
            {
                "input": row.get("input"),
                "expected": expected,
                "actual": actual,
                "score": score,
                "rationale": prediction.rationale,
            }
        )

    aggregate = sum(scores) / len(scores) if scores else None
    record = await repo.record_run(
        tenant_id=tenant_id,
        evaluation_set_id=eval_set.id,
        score=aggregate,
        details={"rows": per_row, "run_id": str(new_execution_id())},
    )

    return {
        "evaluation_id": record.id,
        "evaluation_set_id": eval_set.id,
        "score": aggregate,
        "n": len(scores),
    }
