"""In-memory rate limiting middleware.

Limits requests per caller identity and per request path using a fixed-window
counter. The caller identity is the API key when present, otherwise the client
IP address, so repeated unauthenticated requests are also rate limited.

IMPORTANT: this in-memory limiter protects a single process. When the service
is deployed across multiple workers or instances, operators must either share a
backend (for example Redis) or enforce rate limits at a trusted gateway. The
limits are configured through environment variables (see ``app/config.py``).
"""

from __future__ import annotations

import threading
import time
from typing import Callable, Dict, Optional, Tuple

from starlette.requests import Request
from starlette.responses import JSONResponse, Response

# Defaults are overridden by environment settings at application startup.
DEFAULT_LIMIT = 60
DEFAULT_WINDOW_SECONDS = 60

# Entries older than this are pruned to keep memory bounded.
_PRUNE_AGE_SECONDS = 3600


class RateLimiter:
    """Thread-safe fixed-window rate limiter keyed by (path, caller identity)."""

    def __init__(
        self,
        limit: int = DEFAULT_LIMIT,
        window_seconds: int = DEFAULT_WINDOW_SECONDS,
    ) -> None:
        self._limit = max(1, limit)
        self._window = max(1, window_seconds)
        self._lock = threading.Lock()
        # key -> (window_start, count)
        self._windows: Dict[str, Tuple[float, int]] = {}

    def check(self, key: str) -> Optional[float]:
        """Return ``None`` when the request is allowed, or the ``Retry-After``
        delay in seconds when the caller is rate limited."""
        now = time.time()
        with self._lock:
            self._prune(now)
            window_start, count = self._windows.get(key, (now, 0))
            # Start a new window when the current one has elapsed.
            if now - window_start >= self._window:
                window_start = now
                count = 0
            count += 1
            self._windows[key] = (window_start, count)
            if count > self._limit:
                retry_after = window_start + self._window - now
                return max(retry_after, 0)
        return None

    def _prune(self, now: float) -> None:
        stale = [k for k, (start, _) in self._windows.items() if now - start > _PRUNE_AGE_SECONDS]
        for k in stale:
            self._windows.pop(k, None)


class RateLimitMiddleware:
    def __init__(
        self,
        app: Callable,
        *,
        limiter: RateLimiter,
    ) -> None:
        self.app = app
        self._limiter = limiter

    def _caller_identity(self, request: Request) -> str:
        api_key = request.headers.get("x-api-key") or request.headers.get("authorization")
        if api_key:
            # Hash the credential so the rate-limiter never stores a raw key.
            import hashlib

            return "key:" + hashlib.sha256(api_key.encode()).hexdigest()[:16]
        client = request.client
        host = client.host if client else "unknown"
        return f"ip:{host}"

    def _get_limiter(self, request: Request) -> RateLimiter:
        # Allow the application (or tests) to replace the limiter at runtime via
        # app.state, while falling back to the limiter configured at startup.
        return getattr(request.app.state, "rate_limiter", self._limiter)

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive=receive)
        # Rate limit by path + caller identity so expensive endpoints can be
        # tuned independently in the future.
        limiter = self._get_limiter(request)
        key = f"{request.url.path}:{self._caller_identity(request)}"
        retry_after = limiter.check(key)
        if retry_after is not None:
            response = JSONResponse(
                status_code=429,
                content={
                    "success": False,
                    "error": "Too many requests.",
                    "details": [
                        {
                            "field": "request",
                            "message": "Rate limit exceeded. Try again later.",
                        }
                    ],
                },
                headers={"Retry-After": str(int(retry_after) + 1)},
            )
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)