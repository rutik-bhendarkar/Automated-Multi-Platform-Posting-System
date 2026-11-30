"""Dependency injection and reusable components for the FastAPI application."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import get_settings, is_prospect_discovery_enabled, get_max_query_length

# Bearer token security scheme (for future authentication)
security_scheme = HTTPBearer(auto_error=False)


def get_application_settings() -> get_settings:
    """Dependency to get application settings."""
    return get_settings()


def check_discovery_enabled(
    settings: get_settings = Depends(get_application_settings),
) -> None:
    """Dependency to check if prospect discovery is enabled.

    Raises 503 if discovery is not yet configured.
    """
    if not is_prospect_discovery_enabled():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error_type": "discovery_not_configured",
                "detail": "Prospect discovery pipeline is not yet integrated. "
                "This feature will be available in a future release.",
            },
        )


def get_max_query_length_dependency(
    settings: get_settings = Depends(get_application_settings),
) -> int:
    """Dependency to get the maximum allowed query length."""
    return get_max_query_length()