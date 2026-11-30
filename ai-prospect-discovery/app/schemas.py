"""Pydantic schemas for prospect discovery request/response models."""

from __future__ import annotations

from typing import Optional, List, Dict, Any

from pydantic import Field, validator, root_validator
from pydantic import BaseModel as PydanticBaseModel


class LocationModel(PydanticBaseModel):
    """Geographical location with optional city, state, and country."""

    city: Optional[str] = Field(default=None, description="City name")
    state: Optional[str] = Field(default=None, description="State or province")
    country: Optional[str] = Field(default=None, description="Country name or code")

    class Config:
        """Pydantic configuration."""
        use_enum_values = False

    def __str__(self) -> str:
        """Return a string representation of the location."""
        parts = [self.city or "", self.state or "", self.country or ""]
        parts = [p.strip() for p in parts if p]
        return ", ".join(parts) if parts else "Unknown"


class SocialLinkModel(PydanticBaseModel):
    """A social media platform link."""

    platform: str = Field(description="Name of the social media platform")
    link: str = Field(description="URL to the profile or page")

    @validator("link")
    def link_must_start_with_http(cls, v: str) -> str:
        """Validate that the link starts with http:// or https://."""
        if not v.startswith(("http://", "https://")):
            raise ValueError("Link must start with http:// or https://")
        return v

    @validator("platform")
    def platform_must_not_be_empty(cls, v: str) -> str:
        """Validate that platform is not empty or whitespace."""
        if not v or not v.strip():
            raise ValueError("Platform must not be empty")
        return v.strip()


class ProspectModel(PydanticBaseModel):
    """A discovered prospect with basic information."""

    name: str = Field(description="Prospect name")
    location: Optional[str] = Field(default=None, description="Human-readable location")
    social_links: List[SocialLinkModel] = Field(
        default_factory=list,
        description="Array of social media links",
    )

    @validator("name")
    def name_must_not_be_whitespace(cls, v: str) -> str:
        """Validate name is not whitespace only."""
        if not v or not v.strip():
            raise ValueError("Name must not be empty or whitespace only")
        return v.strip()


class QueryUnderstandingModel(PydanticBaseModel):
    """Structured query understanding from natural language."""

    interest: Optional[str] = Field(
        default=None,
        description="Primary interest or profession mentioned in the query",
    )
    audience: Optional[str] = Field(
        default=None,
        description="Target audience or group description",
    )
    location: Optional[LocationModel] = Field(
        default=None,
        description="Geographical location information",
    )
    target_type: Optional[str] = Field(
        default="unknown",
        description="Type of target: individual, business, organization, or unknown",
    )

    # Valid target types
    VALID_TARGET_TYPES = ["individual", "business", "organization", "unknown"]

    @validator("target_type")
    def target_type_must_be_valid(cls, v: str) -> str:
        """Validate target_type is one of the allowed values."""
        if v not in cls.VALID_TARGET_TYPES:
            raise ValueError(
                f"target_type must be one of: {', '.join(cls.VALID_TARGET_TYPES)}"
            )
        return v

    @validator("interest", pre=True)
    def trim_interest(cls, v: str | None) -> str | None:
        """Trim and normalize interest."""
        if v is None:
            return None
        return v.strip() if v else None

    @validator("audience", pre=True)
    def trim_audience(cls, v: str | None) -> str | None:
        """Trim and normalize audience."""
        if v is None:
            return None
        return v.strip() if v else None

    class Config:
        """Pydantic configuration."""
        use_enum_values = False


class QueryRequestModel(PydanticBaseModel):
    """Request model for the prospect discovery endpoint."""

    query: str = Field(
        description="Natural language query for prospect discovery",
        min_length=1,
        max_length=500,
    )

    @validator("query")
    def query_not_whitespace_only(cls, v: str) -> str:
        """Reject whitespace-only queries."""
        if not v.strip():
            raise ValueError("Query must not be whitespace only")
        return v.strip()

    @validator("query")
    def query_not_empty(cls, v: str) -> str:
        """Reject empty queries."""
        if not v:
            raise ValueError("Query must not be empty")
        return v

    class Config:
        """Pydantic configuration."""
        use_enum_values = False


class QueryResponseModel(PydanticBaseModel):
    """Response model for query understanding."""

    success: bool = Field(description="Indicates if the query was understood successfully")
    query_understanding: Optional[QueryUnderstandingModel] = Field(
        default=None,
        description="Structured query understanding if successful",
    )
    error: Optional[str] = Field(
        default=None,
        description="Error message if understanding failed",
    )
    raw_llm_response: Optional[dict] = Field(
        default=None,
        description="Raw response from LLM for debugging",
    )

    class Config:
        """Pydantic configuration."""
        use_enum_values = False


class ErrorResponseModel(PydanticBaseModel):
    """Standard error response model."""

    detail: str = Field(description="Human-readable error description")
    error_type: str = Field(description "Type of error for programmatic handling")
    path: str = Field(description="API path where the error occurred")

    class Config:
        """Pydantic configuration."""
        use_enum_values = False