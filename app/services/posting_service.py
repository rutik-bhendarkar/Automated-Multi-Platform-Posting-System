"""Orchestrates posting a validated message to every platform.

The service records whether each platform outcome is *uncertain* (the platform
might have accepted the post but confirmation was not received). Uncertain
outcomes are never automatically retried, which prevents duplicate posts when a
request times out after transmission.
"""

import asyncio
import logging
from typing import List, Optional, Sequence, Tuple

from app.config import settings
from app.platforms import BasePlatform, build_platforms
from app.schemas.response import PlatformResult, PostingResponse

logger = logging.getLogger(__name__)

MESSAGE_ALL_OK = "All platforms processed successfully."
MESSAGE_PARTIAL = "Posting completed with partial failures."
MESSAGE_ALL_FAILED = "All platform posting attempts failed."
MESSAGE_NO_PLATFORMS = "No platforms are configured."

# Idempotency record states.
STATE_PENDING = "pending"
STATE_PROCESSING = "processing"
STATE_SUCCEEDED = "succeeded"
STATE_FAILED = "failed"
STATE_INDETERMINATE = "indeterminate"

# Error categories used for the audit trail and idempotency reconciliation.
CATEGORY_AUTH = "auth"
CATEGORY_RATE_LIMIT = "rate_limit"
CATEGORY_NETWORK = "network"
CATEGORY_TIMEOUT = "timeout"
CATEGORY_VALIDATION = "validation"
CATEGORY_NO_CREDENTIALS = "no_credentials"
CATEGORY_UNEXPECTED = "unexpected"
CATEGORY_PARTIAL = "partial"
CATEGORY_MIXED = "mixed"


def categorize_platform_error(error: Optional[str], uncertain: bool) -> str:
    """Return a high-level, non-secret category for a platform failure."""
    if not error:
        return CATEGORY_UNEXPECTED
    if "credentials are not configured" in error:
        return CATEGORY_NO_CREDENTIALS
    if "Authentication failed" in error or "Access forbidden" in error:
        return CATEGORY_AUTH
    if "Rate limit exceeded" in error:
        return CATEGORY_RATE_LIMIT
    if "Request timed out" in error:
        return CATEGORY_TIMEOUT
    if "Network error" in error:
        return CATEGORY_NETWORK
    if "Validation failed" in error or "Unexpected response" in error or "Invalid" in error:
        return CATEGORY_VALIDATION
    if "Unexpected error" in error:
        return CATEGORY_UNEXPECTED
    return CATEGORY_UNEXPECTED


class PostingService:
    """Post one message to platforms concurrently and independently."""

    def __init__(self, platforms: Sequence[BasePlatform]) -> None:
        self._platforms = list(platforms)

    async def publish(self, message: str) -> PostingResponse:
        """Publish a message on every platform and preserve registry order."""
        response, _uncertain, _state = await self.publish_detailed(message)
        return response

    async def publish_selected(
        self, message: str, names: Sequence[str]
    ) -> List[PlatformResult]:
        """Publish to only the named platforms (used for idempotency reconciliation)."""
        selected = [platform for platform in self._platforms if platform.name in names]
        return list(
            await asyncio.gather(
                *(self._post_safely(platform, message) for platform in selected)
            )
        )

    async def publish_detailed(
        self, message: str
    ) -> Tuple[PostingResponse, List[bool], str]:
        """Publish and return the response plus per-platform uncertainty flags.

        Returns:
            (response, uncertain_flags, record_state) where ``record_state`` is
            one of the ``STATE_*`` constants describing the overall idempotency
            record outcome.
        """
        platform_results = list(
            await asyncio.gather(
                *(self._post_safely(platform, message) for platform in self._platforms)
            )
        )
        results: List[PlatformResult] = []
        uncertain_flags: List[bool] = []
        for platform, result in zip(self._platforms, platform_results):
            results.append(result)
            uncertain_flags.append(result.uncertain)

        succeeded = sum(result.status == "success" for result in results)
        total = len(results)
        success_flag, summary = self._summarize(succeeded, total)
        record_state = self._record_state(succeeded, total, uncertain_flags)
        error_category = self._error_category(results)

        response = PostingResponse(
            success=success_flag, message=summary, results=results
        )
        logger.info(
            "Posting finished: %d of %d platforms succeeded (state=%s, category=%s)",
            succeeded,
            total,
            record_state,
            error_category,
        )
        return response, uncertain_flags, record_state

    @staticmethod
    def _record_state(
        succeeded: int, total: int, uncertain_flags: List[bool]
    ) -> str:
        """Classify the overall idempotency record outcome."""
        if total == 0:
            return STATE_FAILED
        if any(uncertain_flags):
            return STATE_INDETERMINATE
        if succeeded == total:
            return STATE_SUCCEEDED
        if succeeded > 0:
            return STATE_SUCCEEDED  # determined partial success
        return STATE_FAILED

    @staticmethod
    def _error_category(results: List[PlatformResult]) -> str:
        """High-level failure category across platforms (never a credential)."""
        categories = {
            categorize_platform_result(r) for r in results if r.status == "failed"
        }
        if not categories:
            return CATEGORY_NO_CREDENTIALS if not results else ""
        if len(categories) == 1:
            return next(iter(categories))
        return CATEGORY_MIXED

    @staticmethod
    async def _post_safely(platform: BasePlatform, message: str) -> PlatformResult:
        """Contain a platform implementation exception to its own result."""
        try:
            return await platform.post_message(message)
        except Exception as exc:
            logger.error(
                "[%s] unexpected failure: %s",
                platform.name,
                type(exc).__name__,
            )
            return PlatformResult(
                platform=platform.name,
                status="failed",
                error=f"Unexpected error ({type(exc).__name__}).",
                uncertain=True,
            )

    @staticmethod
    def _summarize(succeeded: int, total: int) -> Tuple[bool, str]:
        """Return the response success flag and summary for platform outcomes."""
        if total == 0:
            return False, MESSAGE_NO_PLATFORMS
        if succeeded == total:
            return True, MESSAGE_ALL_OK
        if succeeded > 0:
            return True, MESSAGE_PARTIAL
        return False, MESSAGE_ALL_FAILED


def categorize_platform_result(result: PlatformResult) -> str:
    """Public helper: category for a single platform result."""
    return categorize_platform_error(result.error, result.uncertain)


def payload_hash(message: str) -> str:
    """Return a stable SHA-256 fingerprint of the request payload."""
    import hashlib

    return hashlib.sha256(message.encode("utf-8")).hexdigest()


def get_posting_service() -> PostingService:
    """Build the posting service from loaded settings and the platform registry."""
    return PostingService(build_platforms(settings))
