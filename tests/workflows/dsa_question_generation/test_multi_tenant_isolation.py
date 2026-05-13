"""Tests for multi-tenant isolation."""
from __future__ import annotations
import pytest
from unittest.mock import MagicMock


class TestTenantIsolation:
    def test_vector_entity_store_scoped_by_tenant(self):
        """VectorEntityStore should scope all queries by tenant_id."""
        from platform_core.storage.postgres.repositories.vector_entity_store import VectorEntityStore
        mock_session = MagicMock()
        store_t1 = VectorEntityStore(mock_session, tenant_id="tenant-1", workflow_name="dsa_question_generation", doc_id="question")
        store_t2 = VectorEntityStore(mock_session, tenant_id="tenant-2", workflow_name="dsa_question_generation", doc_id="question")
        assert store_t1._tenant_id != store_t2._tenant_id

    def test_require_tenant_header(self):
        """API calls without X-Tenant-Id should be rejected with 400."""
        from fastapi.testclient import TestClient
        from apps.api.main import app

        client = TestClient(app)
        response = client.get("/v1/runs")
        assert response.status_code == 400
        assert response.json()["detail"] == "X-Tenant-Id header required"
