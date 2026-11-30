"""Security response headers middleware.

Adds defence-in-depth headers to every response. Values are chosen to be safe
for a JSON API: no HTML is served, framing is disabled, and MIME sniffing is
blocked.
"""

from __future__ import annotations

from typing import Callable

from starlette.requests import Request
from starlette.responses import Response

# Headers applied to every response.
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "X-XSS-Protection": "1; mode=block",
    "Cache-Control": "no-store, no-cache, must-revalidate, private",
}

# Strict transport security is only advertised over HTTPS (terminated at the
# deployment boundary or a trusted proxy).
HSTS_HEADER = "Strict-Transport-Security"
HSTS_VALUE = "max-age=31536000; includeSubDomains"


class SecurityHeadersMiddleware:
    def __init__(self, app: Callable, *, https: bool = False) -> None:
        self.app = app
        self._https = https

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                headers = message.setdefault("headers", [])
                for name, value in SECURITY_HEADERS.items():
                    headers.append((name.encode(), value.encode()))
                if self._https:
                    headers.append((HSTS_HEADER.encode(), HSTS_VALUE.encode()))
            await send(message)

        await self.app(scope, receive, send_with_headers)