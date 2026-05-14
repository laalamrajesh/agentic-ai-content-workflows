"""Service that orchestrates the trigger flow.

Steps:
1. Validate the tenant exists.
2. Validate the workflow name is registered.
3. Insert a ``workflow_executions`` row in ``queued`` status.
4. Enqueue an SQS message with the minimal payload.
5. Return the execution id for status polling.
"""

from __future__ import annotations

import json
from typing import Any
from uuid import UUID

import aioboto3
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.observability.logging.logger import get_logger
from platform_core.shared.constants import (
    MSG_ATTR_EXECUTION_ID,
    MSG_ATTR_MSG_TYPE,
    MSG_ATTR_TENANT_ID,
    MSG_ATTR_WORKFLOW_NAME,
)
from platform_core.shared.exceptions import (
    ConfigurationError,
    TenantNotFoundError,
    WorkflowNotFoundError,
)
from platform_core.shared.settings import settings
from platform_core.shared.utils import new_execution_id
from platform_core.storage.postgres.repositories.tenant_repository import TenantRepository
from platform_core.storage.postgres.repositories.workflow_execution_repository import (
    WorkflowExecutionRepository,
)
from workflows.workflow_registry import WORKFLOW_REGISTRY

log = get_logger(__name__)


class WorkflowTriggerService:
    def __init__(
        self,
        session: AsyncSession,
        *,
        sqs_session: aioboto3.Session | None = None,
    ) -> None:
        self._session = session
        self._sqs_session = sqs_session or aioboto3.Session(
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
        )

    async def trigger(
        self,
        *,
        tenant_id: str,
        workflow_name: str,
        input_payload: dict[str, Any],
    ) -> UUID:
        if workflow_name not in WORKFLOW_REGISTRY:
            raise WorkflowNotFoundError(
                f"workflow '{workflow_name}' is not registered. "
                f"Available: {sorted(WORKFLOW_REGISTRY)}"
            )
        if not settings.SQS_QUEUE_URL:
            raise ConfigurationError("SQS_QUEUE_URL is not configured")

        tenants = TenantRepository(self._session)
        if not await tenants.exists(tenant_id):
            raise TenantNotFoundError(f"unknown tenant: {tenant_id}")

        execution_id = new_execution_id()
        executions = WorkflowExecutionRepository(self._session)
        await executions.create(
            execution_id=execution_id,
            tenant_id=tenant_id,
            workflow_name=workflow_name,
            input_payload=input_payload,
        )
        # Caller's session_scope commits when the request handler returns.

        await self._enqueue(
            execution_id=str(execution_id),
            tenant_id=tenant_id,
            workflow_name=workflow_name,
        )

        log.info(
            "workflow.triggered",
            execution_id=str(execution_id),
            tenant_id=tenant_id,
            workflow_name=workflow_name,
        )
        return execution_id

    async def enqueue_resume(
        self,
        execution_id: UUID,
        resume_payload: dict[str, Any],
    ) -> None:
        """Enqueue a resume_run SQS message for a HITL-paused execution."""
        if not settings.SQS_QUEUE_URL:
            raise ConfigurationError("SQS_QUEUE_URL is not configured")
        row = await WorkflowExecutionRepository(self._session).get(execution_id)
        from platform_core.shared.enums import ExecutionStatus
        if row.status != ExecutionStatus.AWAITING_HUMAN.value:
            raise ValueError(
                f"Execution {execution_id} is in status {row.status!r}, "
                "expected 'awaiting_human'"
            )
        body = json.dumps(
            {
                "execution_id": str(execution_id),
                "tenant_id": row.tenant_id,
                "workflow_name": row.workflow_name,
                "resume_payload": resume_payload,
            }
        )
        async with self._sqs_session.client("sqs") as sqs:
            await sqs.send_message(
                QueueUrl=settings.SQS_QUEUE_URL,
                MessageBody=body,
                MessageAttributes={
                    MSG_ATTR_EXECUTION_ID: {
                        "DataType": "String",
                        "StringValue": str(execution_id),
                    },
                    MSG_ATTR_TENANT_ID: {
                        "DataType": "String",
                        "StringValue": row.tenant_id,
                    },
                    MSG_ATTR_WORKFLOW_NAME: {
                        "DataType": "String",
                        "StringValue": row.workflow_name,
                    },
                    MSG_ATTR_MSG_TYPE: {
                        "DataType": "String",
                        "StringValue": "resume_run",
                    },
                },
            )

    async def _enqueue(
        self,
        *,
        execution_id: str,
        tenant_id: str,
        workflow_name: str,
    ) -> None:
        body = json.dumps(
            {
                "execution_id": execution_id,
                "tenant_id": tenant_id,
                "workflow_name": workflow_name,
            }
        )
        async with self._sqs_session.client("sqs") as sqs:
            await sqs.send_message(
                QueueUrl=settings.SQS_QUEUE_URL,
                MessageBody=body,
                MessageAttributes={
                    MSG_ATTR_EXECUTION_ID: {
                        "DataType": "String",
                        "StringValue": execution_id,
                    },
                    MSG_ATTR_TENANT_ID: {
                        "DataType": "String",
                        "StringValue": tenant_id,
                    },
                    MSG_ATTR_WORKFLOW_NAME: {
                        "DataType": "String",
                        "StringValue": workflow_name,
                    },
                },
            )
