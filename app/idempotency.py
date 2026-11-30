"""Persistent idempotency for posting requests.

Clients send an ``Idempotency-Key`` header. The first request with a given key
is processed and its outcome is stored in SQLite. A later request with the same
key:

* replays the stored response when the payload matches (no duplicate publish);
* returns ``409`` when the same key is reused with a different payload;
* returns ``409`` when the same key is still being processed (concurrent duplicate).

Record states: ``pending``, ``processing``, ``succeeded``, ``failed``,
``indeterminate``.

An outcome is ``indeterminate`` when a platform might have accepted the post but
confirmation was not received (for example a network timeout after transmission).
Such outcomes are never classified as definitely successful or definitely failed,
and they are never automatically retried. A separate reconciliation endpoint lets
an operator safely retry the unconfirmed platforms.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from app.config import settings
from app.database import Database
from app.schemas.response import PlatformResult, PostingResponse

# A ``processing`` record older than this is treated as stale (the original
# worker almost certainly crashed) and its outcome is reported as indeterminate
# so it can be reconciled rather than blocking forever.
STALE_PROCESSING_SECONDS = 300

CLAIM_NEW = "new"
CLAIM_REPLAY = "replay"
CLAIM_PROCESSING = "processing"
CLAIM_CONFLICT = "conflict_different_payload"


@dataclass
class IdempotencyRecord:
    idempotency_key: str
    payload_hash: str
    request_payload: Optional[str]
    state: str
    created_at: str
    updated_at: str
    response_status: Optional[str]
    response_body: Optional[str]
    platform_states: Optional[Dict[str, Any]]
    error_category: Optional[str]


class IdempotencyStore:
    """Thin layer over the SQLite idempotency table."""

    def __init__(self, database: Database) -> None:
        self._db = database

    async def claim(
        self, idempotency_key: str, payload_hash: str, request_payload: Optional[str] = None
    ) -> Tuple[str, Optional[IdempotencyRecord]]:
        """Atomically claim an idempotency key.

        Returns ``(outcome, record)`` where outcome is one of:
        ``CLAIM_NEW`` (we own it), ``CLAIM_REPLAY`` (terminal record exists),
        ``CLAIM_PROCESSING`` (another worker is handling it),
        ``CLAIM_CONFLICT`` (same key, different payload).
        """

        def work(conn: sqlite3.Connection):
            row = conn.execute(
                "SELECT * FROM idempotency_records WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            if row is not None:
                stored_hash = row["payload_hash"]
                state = row["state"]
                updated_at = row["updated_at"]
                if stored_hash != payload_hash:
                    return CLAIM_CONFLICT, self._row_to_record(row)
                if state == "processing" and not self._is_stale(updated_at):
                    return CLAIM_PROCESSING, self._row_to_record(row)
                # Stale processing record or terminal record: replay it.
                return CLAIM_REPLAY, self._row_to_record(row)

            now = self._now()
            conn.execute(
                "INSERT INTO idempotency_records "
                "(idempotency_key, payload_hash, request_payload, state, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (idempotency_key, payload_hash, request_payload, "processing", now, now),
            )
            return CLAIM_NEW, None

        return await self._db.execute_in_transaction(work)

    async def finalize(
        self,
        idempotency_key: str,
        state: str,
        response_status: Optional[str],
        response_body: Optional[str],
        platform_states: Optional[Dict[str, Any]],
        error_category: Optional[str],
    ) -> None:
        """Mark a claimed record as terminal with its outcome."""

        def work(conn: sqlite3.Connection):
            now = self._now()
            conn.execute(
                "UPDATE idempotency_records "
                "SET state = ?, updated_at = ?, response_status = ?, "
                "response_body = ?, platform_states = ?, error_category = ? "
                "WHERE idempotency_key = ?",
                (
                    state,
                    now,
                    response_status,
                    response_body,
                    json.dumps(platform_states) if platform_states is not None else None,
                    error_category,
                    idempotency_key,
                ),
            )

        await self._db.execute_in_transaction(work)

    async def get(self, idempotency_key: str) -> Optional[IdempotencyRecord]:
        def work(conn: sqlite3.Connection):
            row = conn.execute(
                "SELECT * FROM idempotency_records WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            return self._row_to_record(row) if row else None

        return await self._db.execute_in_transaction(work)

    @staticmethod
    def _is_stale(updated_at: str) -> bool:
        try:
            then = datetime.fromisoformat(updated_at)
        except ValueError:
            return True
        age = (datetime.now(timezone.utc) - then).total_seconds()
        return age > STALE_PROCESSING_SECONDS

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> IdempotencyRecord:
        platform_states: Optional[Dict[str, Any]] = None
        if row["platform_states"] is not None:
            try:
                platform_states = json.loads(row["platform_states"])
            except ValueError:
                platform_states = None
        return IdempotencyRecord(
            idempotency_key=row["idempotency_key"],
            payload_hash=row["payload_hash"],
            request_payload=row["request_payload"],
            state=row["state"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            response_status=row["response_status"],
            response_body=row["response_body"],
            platform_states=platform_states,
            error_category=row["error_category"],
        )


def build_platform_states(results: List[PlatformResult]) -> Dict[str, Any]:
    """Serialize per-platform outcomes for the audit trail."""
    states: Dict[str, Any] = {}
    for result in results:
        states[result.platform] = {
            "status": result.status,
            "uncertain": result.uncertain,
            "posted_url": result.posted_url,
            "error": result.error,
        }
    return states


def record_state_from_results(
    succeeded: int, total: int, uncertain_flags: List[bool]
) -> str:
    if total == 0:
        return "failed"
    if any(uncertain_flags):
        return "indeterminate"
    if succeeded > 0:
        return "succeeded"
    return "failed"


def response_to_json(response: PostingResponse) -> str:
    return response.model_dump_json()


def json_to_response(text: str) -> PostingResponse:
    return PostingResponse.model_validate_json(text)