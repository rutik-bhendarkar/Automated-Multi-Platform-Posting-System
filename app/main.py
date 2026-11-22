"""FastAPI application entry point."""

from fastapi import Depends, FastAPI

from app.config import settings
from app.schemas import PostingRequest, PostingResponse, ValidationErrorResponse
from app.services.posting_service import PostingService, get_posting_service
from app.utils.exception_handlers import register_exception_handlers
from app.utils.logging_config import configure_logging

configure_logging(debug=settings.debug)

# NOTE: settings.debug only controls log verbosity. It is deliberately NOT passed
# to FastAPI(debug=...), because Starlette's debug mode returns exception details
# to the client instead of a clean error response.
app = FastAPI(
    title=settings.app_name,
    description=(
        "A FastAPI service that publishes a short message "
        "across multiple third-party platforms."
    ),
    version="1.0.0",
)

register_exception_handlers(app)


@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """Return the service health status."""
    return {"status": "healthy", "service": settings.app_name}


@app.post(
    "/posting",
    response_model=PostingResponse,
    tags=["Posting"],
    responses={422: {"model": ValidationErrorResponse, "description": "Validation failed"}},
)
async def posting(
    payload: PostingRequest,
    service: PostingService = Depends(get_posting_service),
) -> PostingResponse:
    """Post the validated message to every platform and return per-platform results."""
    return await service.publish(payload.message)


@app.get(
    "/platforms",
    tags=["Platforms"],
    responses={200: {"description": "Platform configuration status"}},
)
async def list_platforms() -> dict:
    """Show all registered integrations and their configuration status."""
    from app.platforms import build_platforms

    from app.config import Settings

    platforms = build_platforms(Settings())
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
    responses={422: {"model": ValidationErrorResponse, "description": "Validation failed"}},
)
async def posting_preview(payload: PostingRequest) -> dict:
    """Preview a message without publishing to any platform.

    Validates the message and checks which platforms are configured.
    Returns per-platform compatibility information and warnings.
    """
    from app.platforms import build_platforms

    from app.config import Settings

    platforms = build_platforms(Settings())
    preview = []

    for p in platforms:
        platform_result = {"platform": p.name, "configured": p.configured}
        # If configured, check that the message can be parsed/validated
        # (this is not a real publish, so we only check the platform config).
        # Any platform-specific warnings would come from the subclass's
        # credential validation; we just report configured/unconfigured here.
        if p.configured:
            platform_result["compatible"] = True
            platform_result["warnings"] = []
        else:
            platform_result["compatible"] = False
            platform_result["warnings"] = [
                "Missing required credentials."
            ]
        preview.append(platform_result)

    return {
        "message": payload.message,
        "valid": True,
        "preview": preview,
    }
