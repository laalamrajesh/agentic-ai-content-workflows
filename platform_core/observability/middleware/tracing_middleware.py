"""ASGI middleware that adds basic tracing context to FastAPI requests.

Each request gets a request id (echoed back as ``X-Request-Id``) and a
structlog binding so subsequent log lines carry method/path/request_id.
The trigger API itself starts a Langfuse trace per workflow trigger; this
middleware is intentionally lightweight and does not nest a Langfuse span
per HTTP request.
"""

from __future__ import annotations

import uuid
from typing import Any

import structlog
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class TracingMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {k.decode().lower(): v.decode() for k, v in scope.get("headers", [])}
        request_id = headers.get("x-request-id") or uuid.uuid4().hex
        method = scope.get("method", "")
        path = scope.get("path", "")

        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            http_method=method,
            http_path=path,
        )

        async def send_with_request_id(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers_list: list[tuple[bytes, bytes]] = list(message.get("headers", []))
                headers_list.append((b"x-request-id", request_id.encode()))
                message["headers"] = headers_list
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        finally:
            structlog.contextvars.unbind_contextvars(
                "request_id",
                "http_method",
                "http_path",
            )

    @staticmethod
    def healthcheck_response() -> dict[str, Any]:
        # Helper so tests can call the middleware in isolation.
        return {"status": "ok"}
