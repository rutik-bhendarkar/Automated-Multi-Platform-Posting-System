"""Response schemas (reusable in Part 3 for real platform results)."""

import datetime as dt
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class PlatformResult(BaseModel):
    """Result of posting the message to a single platform.

    Every platform reports the same fields, whether it succeeded or failed,
    so clients can iterate over ``results`` without platform-specific logic.
    """

    platform: str
    status: Literal["success", "failed"]
    posted_url: Optional[str] = Field(
        default=None, description="URL of the published post, or null on failure."
    )
    public_access: bool = Field(
        default=False,
        description="Whether the platform's response indicates the post is publicly accessible.",
    )
    date: Optional[dt.date] = Field(
        default=None, description="UTC date when the post was published (YYYY-MM-DD), or null on failure."
    )
    time: Optional[dt.time] = Field(
        default=None, description="UTC time when the post was published (HH:MM:SS), or null on failure."
    )
    error: Optional[str] = Field(
        default=None, description="Error description on failure, or null on success. Credentials are always redacted."
    )
    uncertain: bool = Field(
        default=False,
        description=(
            "True when the platform might have accepted the post but confirmation "
            "was not received (for example a network timeout after transmission). "
            "Such outcomes are not retried automatically."
        ),
    )


class PostingResponse(BaseModel):
    """Response of POST /posting.

    ``success`` is true when at least one platform published the message, and
    false when none did (including when no platforms are configured). The
    per-platform outcomes are always in ``results``, in platform order.
    """

    success: bool = Field(
        description="True if at least one platform posted successfully, otherwise false."
    )
    message: str = Field(
        description="Overall outcome: 'All platforms processed successfully.', "
        "'Posting completed with partial failures.' or "
        "'All platform posting attempts failed.'"
    )
    results: List[PlatformResult] = Field(default_factory=list)
    idempotency_key: Optional[str] = Field(
        default=None,
        description="Echo of the Idempotency-Key request header, when one was provided.",
    )
    replayed: bool = Field(
        default=False,
        description="True when this response was replayed from a previous idempotent request.",
    )


class ErrorDetail(BaseModel):
    """A single validation problem."""

    field: str
    message: str


class ValidationErrorResponse(BaseModel):
    """Response returned when the request is invalid."""

    success: bool = False
    error: str = "Validation failed"
    details: List[ErrorDetail]
