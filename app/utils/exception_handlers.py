"""Custom exception handlers that return clean, consistent error bodies."""

import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)

PLATFORM_FIELDS = {"platform", "platforms"}


def _format_error(error: dict) -> dict:
    """Convert one Pydantic error into {"field", "message"}."""
    error_type = error.get("type", "")

    if error_type == "json_invalid":
        # Pydantic reports the character position as the location; hide it.
        return {"field": "body", "message": "Request body is not valid JSON."}

    loc = [str(part) for part in error.get("loc", []) if part != "body"]
    field = ".".join(loc) or "body"
    message = error.get("msg", "Invalid value.")

    if error_type == "value_error":
        # Pydantic prefixes custom ValueErrors with "Value error, ".
        message = message.removeprefix("Value error, ")
    elif error_type == "extra_forbidden":
        message = f"Field '{field}' is not allowed."
        if field in PLATFORM_FIELDS:
            message += " Platform selection is handled internally."
    elif error_type == "missing":
        message = f"Field '{field}' is required."

    return {"field": field, "message": message}


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Standardize HTTP exception responses.

    Returns ``{success, error, details}`` so all endpoints (including 401/403)
    conform to the same schema as validation errors.
    """
    detail = exc.detail if hasattr(exc, "detail") else str(exc)
    # Some handlers (for example ``require_api_key``) set headers too.
    headers = getattr(exc, "headers", None)
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "error": detail, "details": []},
        headers=headers,
    )


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """422 for invalid request data."""
    details = [_format_error(err) for err in exc.errors()]
    return JSONResponse(
        status_code=422,
        content={"success": False, "error": "Validation failed", "details": details},
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """500 for anything unexpected. Never exposes exception details to the client."""
    logger.error(
        "Unhandled error on %s %s: %s", request.method, request.url.path, type(exc).__name__
    )
    return JSONResponse(
        status_code=500,
        content={"success": False, "error": "Internal server error."},
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
