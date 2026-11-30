"""Request body size limit middleware.

Rejects oversized bodies early (HTTP 413) before they reach the application,
protecting against denial of service through large payloads.
"""

from __future__ import annotations

from typing import Callable

from starlette.requests import Request
from starlette.responses import JSONResponse

# Default maximum request body size: 1 MB. The posting endpoint only ever
# needs a short message plus one URL, so this is more than sufficient.
DEFAULT_MAX_BODY_SIZE = 1 * 1024 * 1024


class BodySizeMiddleware:
    def __init__(self, app: Callable, *, max_body_size: int = DEFAULT_MAX_BODY_SIZE) -> None:
        self.app = app
        self._max_body_size = max_body_size

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive=receive)
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                size = int(content_length)
            except ValueError:
                size = 0
            if size > self._max_body_size:
                response = JSONResponse(
                    status_code=413,
                    content={
                        "success": False,
                        "error": "Request entity too large.",
                        "details": [
                            {
                                "field": "body",
                                "message": f"Request body exceeds {self._max_body_size} bytes.",
                            }
                        ],
                    },
                )
                await response(scope, receive, send)
                return

        await self.app(scope, receive, send)