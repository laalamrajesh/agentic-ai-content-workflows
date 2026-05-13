"""FastAPI application entrypoint for the trigger API.

Run with: ``uvicorn apps.api.main:app``
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from apps.api.routes import trigger_workflow_router
from apps.api.routes.runs_route import router as runs_router
from apps.api.routes.library_route import router as library_router
from apps.api.routes.competitors_route import router as competitors_router
from apps.api.routes.evals_route import router as evals_router
from apps.api.routes.feedback_route import router as feedback_router
from apps.api.routes.admin_route import router as admin_router
from apps.api.routes.skills_route import router as skills_router
from apps.api.routes.resume_route import router as resume_router
from apps.api.routes.stream_route import router as stream_router
from platform_core.observability.logging.logger import configure_logging, get_logger
from platform_core.observability.middleware.tracing_middleware import TracingMiddleware
from platform_core.observability.tracing.langfuse_tracer import get_langfuse_tracer
from platform_core.shared.settings import settings

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    log.info("api.start", env=settings.APP_ENV)
    # Eagerly instantiate the Langfuse client so misconfiguration shows up
    # at boot rather than on the first traced call.
    get_langfuse_tracer()
    try:
        yield
    finally:
        get_langfuse_tracer().flush()
        log.info("api.stop")


app = FastAPI(
    title="Agentic Workflow Platform",
    version="0.1.0",
    description="Multi-tenant agentic workflow trigger API.",
    lifespan=lifespan,
)
app.add_middleware(TracingMiddleware)
app.include_router(trigger_workflow_router)
app.include_router(runs_router)
app.include_router(library_router)
app.include_router(competitors_router)
app.include_router(evals_router)
app.include_router(feedback_router)
app.include_router(admin_router)
app.include_router(skills_router)
app.include_router(resume_router)
app.include_router(stream_router)


@app.get("/healthz", tags=["meta"])
async def healthz() -> JSONResponse:
    return JSONResponse({"status": "ok"})
