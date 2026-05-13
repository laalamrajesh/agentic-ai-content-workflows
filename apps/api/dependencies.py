"""API-level FastAPI dependencies."""
from __future__ import annotations
from fastapi import Header, HTTPException
from platform_core.shared.settings import get_settings

async def require_tenant_id(x_tenant_id: str | None = Header(None, alias="X-Tenant-Id")) -> str:
    """Extract and validate the X-Tenant-Id header."""
    if x_tenant_id:
        return x_tenant_id
    s = get_settings()
    if s.ALLOW_DEFAULT_TENANT:
        return s.DEFAULT_TENANT_ID
    raise HTTPException(status_code=400, detail="X-Tenant-Id header required")
