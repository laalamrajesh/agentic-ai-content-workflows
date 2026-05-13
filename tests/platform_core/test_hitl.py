"""Tests for HITL (Human-In-The-Loop) platform components."""
from __future__ import annotations
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from platform_core.orchestration.hitl.manual_gate import ManualGatePayload, ManualGateResume


class TestManualGatePayload:
    def test_payload_creation(self):
        payload = ManualGatePayload(
            gate_id="test.gate",
            title="Test Review",
            snapshot_md="# Test artefact",
            dimensions=[{"id": "clarity", "label": "Clarity"}],
            context={"verdict": "NEEDS_REVIEW", "next_node": "next"},
        )
        assert payload.gate_id == "test.gate"
        assert payload.title == "Test Review"
        assert len(payload.dimensions) == 1

    def test_payload_serialization(self):
        payload = ManualGatePayload(
            gate_id="test.gate",
            title="Test Review",
            snapshot_md="# Test",
            dimensions=[],
            context={},
        )
        d = payload.model_dump()
        assert "gate_id" in d
        assert "snapshot_md" in d

    def test_resume_parse(self):
        resume = ManualGateResume(
            action="APPROVE",
            comments="Looks good",
            edited_content_md=None,
            next_key="persist",
        )
        assert resume.action == "APPROVE"
        assert resume.next_key == "persist"
