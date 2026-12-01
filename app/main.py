"""FastAPI application entry point.

Security posture (Part 3):
* ``GET /health`` is public and returns only basic health information.
* All operational endpoints (``POST /posting``, ``POST /posting/preview``,
  ``GET /platforms`` and the admin idempotency endpoints) require a valid API
  key (``X-API-Key`` header, compared in constant time).
* Request ID, security headers, body-size limits and per-caller rate limiting
  are enforced by middleware for every request.
* ``POST /posting`` supports persistent idempotency via the ``Idempotency-Key``
  header so retries after a timeout cannot publish duplicates.
"""

import logging
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from app.auth import require_api_key
from app.config import settings
from app.database import Database
from app.idempotency import (
    CLAIM_CONFLICT,
    CLAIM_NEW,
    CLAIM_PROCESSING,
    CLAIM_REPLAY,
    IdempotencyStore,
    build_platform_states,
    json_to_response,
)
from app.middleware.body_size import BodySizeMiddleware
from app.middleware.rate_limit import RateLimiter, RateLimitMiddleware
from app.middleware.request_id import RequestIDMiddleware, set_idempotency_key
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.platforms import build_platforms
from app.schemas import PostingRequest, PostingResponse, ValidationErrorResponse
from app.services.posting_service import (
    PostingService,
    categorize_platform_result,
    get_posting_service,
    payload_hash,
)
from app.utils.exception_handlers import (
    http_exception_handler,
    register_exception_handlers,
)
from app.utils.logging_config import configure_logging

configure_logging(debug=settings.debug)

# Fail closed in production when authentication is not configured.
settings.require_auth_configured()

app = FastAPI(
    title=settings.app_name,
    description=(
        "A FastAPI service that publishes a short message "
        "across multiple third-party platforms."
    ),
    version="1.0.0",
    # Interactive documentation is only available in non-production environments.
    # It is disabled in production to avoid exposing the API surface to
    # unauthenticated reconnaissance.
    docs_url=None if settings.is_production() else "/docs",
    redoc_url=None if settings.is_production() else "/redoc",
    openapi_url=None if settings.is_production() else "/openapi.json",
)

# Persistent idempotency store and rate limiter. The database connects lazily
# on first use; the store survives application restarts.
database = Database(settings.database_url)
idempotency_store = IdempotencyStore(database)
rate_limiter = RateLimiter(
    limit=settings.rate_limit_requests,
    window_seconds=settings.rate_limit_window_seconds,
)
app.state.rate_limiter = rate_limiter

# Middleware (first added = outermost = sees the request and response first).
# Trusted hosts reject unconfigured hosts before anything else runs.
if settings.trusted_hosts:
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=settings.trusted_hosts
    )
app.add_middleware(RequestIDMiddleware)
app.add_middleware(
    SecurityHeadersMiddleware, https=settings.is_production()
)
if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=not any(o == "*" for o in settings.cors_origins),
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )
app.add_middleware(RateLimitMiddleware, limiter=rate_limiter)
app.add_middleware(BodySizeMiddleware)

register_exception_handlers(app)
app.add_exception_handler(HTTPException, http_exception_handler)


@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """Return the service health status.

    Intentionally limited to basic health information: no environment variables,
    tokens or internal configuration are ever exposed.
    """
    return {"status": "healthy", "service": settings.app_name}


@app.post(
    "/posting",
    response_model=PostingResponse,
    tags=["Posting"],
    responses={401: {"description": "Missing or invalid API key."},
               409: {"description": "Idempotency key conflict."},
               422: {"model": ValidationErrorResponse, "description": "Validation failed"}},
)
async def posting(
    request: Request,
    payload: PostingRequest,
    service: PostingService = Depends(get_posting_service),
    _caller: str = Depends(require_api_key),
) -> PostingResponse:
    """Post the validated message to every platform and return per-platform results.

    Idempotency: when an ``Idempotency-Key`` header is supplied, the outcome is
    stored persistently. Reusing the same key with the same payload replays the
    stored response (no duplicate publish); reusing it with a different payload
    or while a request is still in progress returns ``409``.
    """
    idempotency_key: Optional[str] = request.headers.get("idempotency-key")
    set_idempotency_key(idempotency_key)

    if idempotency_key:
        outcome, record = await idempotency_store.claim(
            idempotency_key, payload_hash(payload.message), payload.message
        )
        if outcome == CLAIM_CONFLICT:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Idempotency-Key reused with a different payload.",
            )
        if outcome == CLAIM_PROCESSING:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A request with this Idempotency-Key is already being "
                       "processed. Retry later.",
                headers={"Retry-After": "5"},
            )
        if outcome == CLAIM_REPLAY:
            response = json_to_response(record.response_body)
            response.replayed = True
            response.idempotency_key = idempotency_key
            return response
        # CLAIM_NEW: fall through and process.

    response, uncertain_flags, record_state = await service.publish_detailed(
        payload.message
    )
    response.idempotency_key = idempotency_key

    if idempotency_key:
        succeeded = sum(result.status == "success" for result in response.results)
        error_categories = {
            categorize_platform_result(r)
            for r in response.results
            if r.status == "failed"
        }
        if len(error_categories) == 1:
            error_category = next(iter(error_categories))
        elif error_categories:
            error_category = "mixed"
        else:
            error_category = ""
        await idempotency_store.finalize(
            idempotency_key,
            record_state,
            "200",
            response.model_dump_json(),
            build_platform_states(response.results),
            error_category,
        )
    return response


@app.get(
    "/platforms",
    tags=["Platforms"],
    responses={200: {"description": "Platform configuration status"},
               401: {"description": "Missing or invalid API key."}},
)
async def list_platforms(_caller: str = Depends(require_api_key)) -> dict:
    """Show all registered integrations and their configuration status.

    Only configuration status is reported; credential values are never returned.
    """
    platforms = build_platforms(settings)
    results = []
    for p in platforms:
        results.append(
            {
                "name": p.name,
                "enabled": True,
                "configured": p.configured,
                "status": p.status(),
            }
        )
    return {"platforms": results}


@app.post(
    "/posting/preview",
    response_model=dict,
    tags=["Preview"],
    responses={401: {"description": "Missing or invalid API key."},
               422: {"model": ValidationErrorResponse, "description": "Validation failed"}},
)
async def posting_preview(
    request: Request,
    payload: PostingRequest,
    _caller: str = Depends(require_api_key),
) -> dict:
    """Preview a message without publishing to any platform.

    Validates the message and checks which platforms are configured.
    """
    idempotency_key: Optional[str] = request.headers.get("idempotency-key")
    platforms = build_platforms(settings)
    preview = []
    for p in platforms:
        platform_result = {"platform": p.name, "configured": p.configured}
        if p.configured:
            platform_result["compatible"] = True
            platform_result["warnings"] = []
        else:
            platform_result["compatible"] = False
            platform_result["warnings"] = ["Missing required credentials."]
        preview.append(platform_result)

    result = {
        "message": payload.message,
        "valid": True,
        "preview": preview,
    }
    if idempotency_key:
        result["idempotency_key"] = idempotency_key
    return result


# ---------------------------------------------------------------------------
# Admin: idempotency inspection and reconciliation (authenticated).
# ---------------------------------------------------------------------------

@app.get(
    "/admin/idempotency/{key}",
    tags=["Admin"],
    responses={401: {"description": "Missing or invalid API key."},
               404: {"description": "Idempotency record not found."}},
)
async def admin_get_idempotency(
    key: str, _caller: str = Depends(require_api_key)
) -> dict:
    """Inspect a stored idempotency record (audit trail)."""
    record = await idempotency_store.get(key)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Idempotency record not found.",
        )
    return {
        "idempotency_key": record.idempotency_key,
        "state": record.state,
        "created_at": record.created_at,
        "updated_at": record.updated_at,
        "response_status": record.response_status,
        "error_category": record.error_category,
        "platform_states": record.platform_states,
        "response": (
            json_to_response(record.response_body)
            if record.response_body
            else None
        ),
    }


@app.post(
    "/admin/idempotency/{key}/reconcile",
    tags=["Admin"],
    responses={400: {"description": "Record is not indeterminate."},
               401: {"description": "Missing or invalid API key."},
               404: {"description": "Idempotency record not found."}},
)
async def admin_reconcile_idempotency(
    key: str,
    service: PostingService = Depends(get_posting_service),
    _caller: str = Depends(require_api_key),
) -> dict:
    """Reconcile an indeterminate idempotency record.

    Republishes only the platforms that were not confirmed successful, under a
    brand-new idempotency key, so already-confirmed publications are not
    repeated. Returns the new record key for the caller to poll.
    """
    record = await idempotency_store.get(key)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Idempotency record not found.",
        )
    if record.state != "indeterminate":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only indeterminate records can be reconciled.",
        )

    message = record.request_payload
    if not message:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No payload stored for this record; cannot reconcile.",
        )

    platform_states = record.platform_states or {}
    unconfirmed = [
        name
        for name, state in platform_states.items()
        if state.get("status") != "success"
    ]
    if not unconfirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No unconfirmed platforms to reconcile.",
        )

    new_key = key + "-reconcile"
    new_hash = payload_hash(message)
    outcome, _ = await idempotency_store.claim(
        new_key, new_hash, message
    )
    if outcome == CLAIM_PROCESSING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A reconciliation for this record is already in progress.",
            headers={"Retry-After": "5"},
        )
    if outcome == CLAIM_CONFLICT:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Reconciliation key already exists.",
        )

    results = await service.publish_selected(message, unconfirmed)
    succeeded = sum(r.status == "success" for r in results)
    total = len(results)
    new_state = (
        "succeeded" if succeeded > 0 and not any(r.uncertain for r in results)
        else ("failed" if succeeded == 0 else "indeterminate")
    )
    platform_states_new = build_platform_states(results)
    error_categories = {
        categorize_platform_result(r) for r in results if r.status == "failed"
    }
    error_category = (
        next(iter(error_categories))
        if len(error_categories) == 1
        else ("mixed" if error_categories else "")
    )
    response_body = PostingResponse(
        success=succeeded > 0,
        message=("Reconciliation completed." if succeeded > 0 else "Reconciliation failed."),
        results=results,
    )
    await idempotency_store.finalize(
        new_key,
        new_state,
        "200",
        response_body.model_dump_json(),
        platform_states_new,
        error_category,
    )
    return {
        "reconciled_key": new_key,
        "state": new_state,
        "platforms": platform_states_new,
    }
