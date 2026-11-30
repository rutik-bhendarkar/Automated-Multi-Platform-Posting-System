"""Request ID middleware.

Every request is assigned a stable identifier (from the ``X-Request-ID`` header
or a freshly generated UUID) that is echoed in the ``X-Request-ID`` response
header and exposed to structured logging through context variables.

No authentication headers or credentials are ever stored in these variables.
"""

from __future__ import annotations

import contextvars
import uuid
from typing import Callable, Optional

from starlette.requests import Request
from starlette.responses import Response

REQUEST_ID_HEADER = "x-request-id"
RESPONSE_REQUEST_ID_HEADER = "X-Request-ID"

# Context variables so loggers can include request context without threading it
# through every call site. Credentials and full headers are deliberately
# excluded.
request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "request_id", default="-"
)
caller_id_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "caller_id", default="-"
)
idempotency_key_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "idempotency_key", default="-"
)


def get_request_id() -> str:
    """Return the request ID for the current context (or ``-`` outside a request)."""
    return request_id_var.get("-")


def set_caller_id(caller_id: str):
    caller_id_var.set(caller_id)


def set_idempotency_key(key: Optional[str]):
    idempotency_key_var.set(key or "-")


class RequestIDMiddleware:
    def __init__(self, app: Callable) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive=receive)
        request_id = request.headers.get(REQUEST_ID_HEADER) or str(uuid.uuid4())

        # Reset per-request context so values never leak between requests.
        tokens = (
            request_id_var.set(request_id),
            caller_id_var.set("-"),
            idempotency_key_var.set("-"),
        )

        async def send_with_request_id(message):
            if message["type"] == "http.response.start":
                headers = message.setdefault("headers", [])
                headers.append(
                    (RESPONSE_REQUEST_ID_HEADER.encode(), request_id.encode())
                )
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        finally:
            request_id_var.reset(tokens[0])
            caller_id_var.reset(tokens[1])
            idempotency_key_var.reset(tokens[2])