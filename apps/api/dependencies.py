"""API-level FastAPI dependencies."""
from __future__ import annotations
from fastapi import Header, HTTPException

async def require_tenant_id(x_tenant_id: str | None = Header(None, alias="X-Tenant-Id")) -> str:
    """Extract and validate the X-Tenant-Id header."""
    if not x_tenant_id or not x_tenant_id.strip():
        raise HTTPException(status_code=400, detail="X-Tenant-Id header required")
    return x_tenant_id.strip()
