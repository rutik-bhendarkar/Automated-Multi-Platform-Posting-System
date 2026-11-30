"""Persistent SQLite database for the idempotency store.

The connection is opened lazily and all blocking SQLite calls are executed in a
worker thread so the async FastAPI event loop is never blocked. Schema migrations
are applied from ``app/migrations`` on first connect.
"""

from __future__ import annotations

import asyncio
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, List

_MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


def _connect(database_url: str) -> sqlite3.Connection:
    path = database_url
    if path.startswith("sqlite:///"):
        path = path[len("sqlite:///"):]
    # Ensure the directory exists.
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    conn = sqlite3.connect(path, timeout=30.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def _transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Run a block inside an immediate (write) transaction.

    ``BEGIN IMMEDIATE`` acquires the write lock up front so concurrent workers
    serializing on the same idempotency key cannot both claim processing.
    """
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise


class Database:
    def __init__(self, database_url: str) -> None:
        self._database_url = database_url
        self._conn: sqlite3.Connection | None = None
        self._lock = asyncio.Lock()

    async def _ensure_connected(self) -> None:
        if self._conn is None:
            # Blocking I/O (file creation + migration) off the event loop.
            await asyncio.to_thread(self._init_sync)
        assert self._conn is not None

    def _init_sync(self) -> None:
        self._conn = _connect(self._database_url)
        self._apply_migrations(self._conn)

    @staticmethod
    def _apply_migrations(conn: sqlite3.Connection) -> None:
        migration_files: List[Path] = sorted(_MIGRATIONS_DIR.glob("*.sql"))
        with _transaction(conn) as c:
            for migration_file in migration_files:
                sql = migration_file.read_text(encoding="utf-8")
                c.executescript(sql)

    async def execute(self, *args, **kwargs):
        await self._ensure_connected()
        assert self._conn is not None
        return await asyncio.to_thread(self._conn.execute, *args, **kwargs)

    async def execute_in_transaction(self, func):
        """Run ``func(conn)`` inside a serialized immediate transaction.

        Only one transaction runs at a time, which is sufficient for the
        idempotency claim/finalize flow on a single instance.
        """
        await self._ensure_connected()
        assert self._conn is not None
        async with self._lock:
            return await asyncio.to_thread(self._run_transaction, func)

    def _run_transaction(self, func):
        with _transaction(self._conn) as conn:
            return func(conn)

    async def close(self) -> None:
        if self._conn is not None:
            await asyncio.to_thread(self._conn.close)
            self._conn = None