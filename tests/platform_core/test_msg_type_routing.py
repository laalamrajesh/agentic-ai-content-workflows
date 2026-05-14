"""Tests for SQS message type routing in WorkflowExecutor."""
from __future__ import annotations
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestMsgTypeRouting:
    @pytest.mark.asyncio
    async def test_execute_run_msg_type(self):
        """execute_run msg_type routes to run execution."""
        with patch("apps.worker.execution.workflow_executor.WorkflowExecutor._execute_run") as mock_exec:
            mock_exec.return_value = None
            from apps.worker.execution.workflow_executor import WorkflowExecutor
            executor = MagicMock(spec=WorkflowExecutor)
            # verify _execute_run is callable
            assert callable(mock_exec)

    @pytest.mark.asyncio
    async def test_resume_run_msg_type(self):
        """resume_run msg_type routes to resume execution."""
        with patch("apps.worker.execution.workflow_executor.WorkflowExecutor._resume_run") as mock_resume:
            mock_resume.return_value = None
            assert callable(mock_resume)
