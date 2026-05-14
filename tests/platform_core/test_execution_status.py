"""Tests for ExecutionStatus enum including AWAITING_HUMAN."""
from __future__ import annotations
import pytest
from platform_core.shared.enums import ExecutionStatus


def test_awaiting_human_status():
    assert ExecutionStatus.AWAITING_HUMAN.value == "awaiting_human"


def test_all_terminal_statuses():
    terminal = {ExecutionStatus.COMPLETED, ExecutionStatus.FAILED}
    assert ExecutionStatus.AWAITING_HUMAN not in terminal
    assert ExecutionStatus.RUNNING not in terminal


def test_status_from_value():
    status = ExecutionStatus("awaiting_human")
    assert status == ExecutionStatus.AWAITING_HUMAN
