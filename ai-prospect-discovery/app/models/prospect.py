"""Prospect model for discovered prospects."""

from __future__ import annotations

from typing import Optional, List
from pydantic import BaseModel, Field, validator


class SocialLinkModel(BaseModel):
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


class ProspectModel(BaseModel):
    """A discovered prospect with basic information."""

    name: str = Field(description="Prospect name")
    location: Optional[str] = Field(
        default=None, description="Human-readable location"
    )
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