"""Orchestrates posting a validated message to every platform."""

import asyncio
import hashlib
import json
import logging
import sqlite3
import os
from typing import List, Sequence, Tuple

from app.config import settings
from app.platforms import BasePlatform, build_platforms
from app.schemas.response import PlatformResult, PostingResponse

logger = logging.getLogger(__name__)

MESSAGE_ALL_OK = "All platforms processed successfully."
MESSAGE_PARTIAL = "Posting completed with partial failures."
MESSAGE_ALL_FAILED = "All platform posting attempts failed."
MESSAGE_NO_PLATFORMS = "No platforms are configured."

# SQLite database path (relative to project root)
_IDEMPOTENCY_DB = os.path.join(os.path.dirname(os.path.dirname(__file__)), "idempotency.db")


class PostingService:
    """Posts one message to all platforms concurrently and independently.

    Meaning of the top-level ``success``: it is True when AT LEAST ONE platform
    published the message successfully, and False when none did. Every
    platform's own outcome is always available in ``results``.
    """

    def __init__(self, platforms: Sequence[BasePlatform]) -> None:
        self._platforms = list(platforms)

    async def publish(
        self,
        message: str,
        idempotency_key: str | None = None,
    ) -> PostingResponse:
        """Post ``message`` to every platform and combine the results (in order).

        If ``idempotency_key`` is provided, the system will:
        - Return the previous result if the same key and message were used.
        - Reject the same key with a different message.
        - Allow the key with a new message to proceed.
        """
        # Check idempotency if key provided
        if idempotency_key:
            cached, cached_result = _get_result(idempotency_key, message)
            if cached is not None:
                logger.info(
                    "[Idempotency] Returning cached result for key %s", idempotency_key
                )
                return cached_result
            # Check if same key was used with a different message
            existing = _get_db().execute(
                "SELECT message_hash FROM idempotency WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            if existing and existing[0] != hashlib.sha256(message.encode("utf-8")).hexdigest():
                # Same key with different message - reject
                from fastapi import FastAPI

                raise ValueError(
                    f"Idempotency key '{idempotency_key}' already used with a different message."
                )

        results: List[PlatformResult] = list(
            await asyncio.gather(*(self._post_safely(p, message) for p in self._platforms))
        )
        succeeded = sum(1 for result in results if result.status == "success")
        success, summary = self._summarize(succeeded, len(results))
        logger.info("Posting finished: %d of %d platforms succeeded", succeeded, len(results))

        # Store result for future idempotency reuse
        result = PostingResponse(success=success, message=summary, results=results)
        try:
            _store_result(idempotency_key or "", message, result)
        except Exception as exc:
            logger.warning("Failed to store idempotency result: %s", exc)

        return result

    @staticmethod
    async def _post_safely(platform: BasePlatform, message: str) -> PlatformResult:
        """Safety net: an exception from one platform can never stop the others."""
        try:
            return await platform.post_message(message)
        except Exception as exc:  # noqa: BLE001
            logger.error("[%s] unexpected failure: %s", platform.name, type(exc).__name__)
            return PlatformResult(
                platform=platform.name,
                status="failed",
                error=f"Unexpected error ({type(exc).__name__}).",
            )

    @staticmethod
    def _clear_old_results(days: int = 30) -> None:
        """Clear idempotency results older than the specified number of days."""
        import datetime as dt
        cutoff = dt.datetime.now() - dt.timedelta(days=days)
        conn = _get_db()
        conn.execute("DELETE FROM idempotency WHERE created_at < ?", (cutoff.isoformat(),))
        conn.commit()
        conn.close()
    
class PostingService:
    """FastAPI dependency that builds the service with all real platforms."""

