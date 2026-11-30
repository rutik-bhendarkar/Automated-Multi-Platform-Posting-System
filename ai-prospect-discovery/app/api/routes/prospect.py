"""Prospect discovery API routes."""

from fastapi import APIRouter, HTTPException, status, Depends

from app.schemas import (
    QueryRequestModel,
    QueryResponseModel,
    ErrorResponseModel,
    ProspectModel,
    QueryUnderstandingModel,
)
from app.dependencies import get_application_settings, check_discovery_enabled
from app.config import get_settings, is_prospect_discovery_enabled
from app.services.query_service import QueryUnderstandingService

router = APIRouter(prefix="/prospect", tags=["prospect-discovery"])


@router.post(
    "/discovery",
    response_model=QueryResponseModel,
    responses={503: {"model": ErrorResponseModel}},
)
async def prospect_discovery(
    request: QueryRequestModel,
    settings: get_settings = Depends(get_application_settings),
) -> QueryResponseModel:
    """POST /prospect-discovery endpoint.

    Accepts a natural language query for prospect discovery and returns
    structured query understanding.

    Args:
        request: The query request containing the natural language query.
        settings: Application settings dependency.

    Returns:
        QueryResponseModel with structured query understanding or error.
    """
    # Validate that prospect discovery is enabled/configured
    if not is_prospect_discovery_enabled():
        from fastapi.responses import JSONResponse

        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "success": False,
                "query_understanding": None,
                "error": "Prospect discovery pipeline is not yet integrated. "
                "This feature will be available in a future release.",
                "raw_llm_response": None,
            },
        )

    # Initialize query understanding service
    service = QueryUnderstandingService()

    # Parse the query into structured understanding
    try:
        understanding = service.parse_query(request.query)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        )

    # Convert to response model
    from app.schemas import QueryUnderstandingModel as QUM

    # Build the response
    response = QueryResponseModel(
        success=True,
        query_understanding=understanding,
        error=None,
        raw_llm_response=None,
    )

    return response


@router.get("/health", include_in_schema=False)
async def api_health() -> dict:
    """Health check for the API."""
    from app.config import get_settings

    return {
        "status": "healthy",
        "application": "AI-Powered Multi-Platform Prospect Discovery API",
        "version": "1.0.0",
    }