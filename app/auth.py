"""API-key authentication for protected operational endpoints.

The service authenticates callers with a single ``POSTING_API_KEY`` sent in the
``X-API-Key`` request header. Credential comparison uses
:func:`secrets.compare_digest` so timing information cannot leak the key.

Never log the API key or the ``Authorization``/``X-API-Key`` header.
"""

from __future__ import annotations

import secrets
from typing import Optional

import app.config as _config_module
from fastapi import HTTPException, Request, status
from app.middleware.request_id import set_caller_id

# Header used to transport the API key. ``Authorization: Bearer <key>`` is also
# accepted so operators can use standard bearer-tooling, but the value is never
# logged.
API_KEY_HEADER = "X-API-Key"
AUTHORIZATION_HEADER = "authorization"


def _extract_api_key(request: Request) -> Optional[str]:
    """Read the caller's credential without ever returning it for logging."""
    # Prefer the dedicated header; fall back to standard bearer auth.
    key = request.headers.get(API_KEY_HEADER)
    if key:
        return key
    authorization = request.headers.get(AUTHORIZATION_HEADER, "")
    if authorization.lower().startswith("bearer "):
        return authorization[len("bearer "):].strip()
    return None


def _is_valid_api_key(provided: Optional[str]) -> bool:
    """Constant-time comparison of the caller key against the configured key."""
    if not provided:
        return False
    expected = _config_module.settings.posting_api_key
    if not expected:
        # Authentication is not configured: fail closed.
        return False
    return secrets.compare_digest(provided, expected)


async def require_api_key(request: Request) -> str:
    """FastAPI dependency: authenticate the caller and return their identity.

    Returns the caller identity (the API key prefix, never the full key) for use
    in rate limiting and audit logging.

    Raises:
        HTTPException(401): when the credential is missing or invalid.
        HTTPException(503): when authentication is not configured on the server.
    """
    if not _config_module.settings.posting_api_key:
        # Fail closed: the operator must set POSTING_API_KEY before any protected
        # endpoint can be used.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured on this service.",
        )

    provided = _extract_api_key(request)
    if not _is_valid_api_key(provided):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid API key.",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    # Return a stable, non-secret caller identity for rate limiting/audit.
    caller = provided[:8]
    set_caller_id(caller)
    return caller