"""Persistent SQLite database for the idempotency store.

The connection is opened lazily and all blocking SQLite calls are executed in a
worker thread so the async FastAPI event loop is never blocked. Schema migrations
are applied from ``app/migrations`` on first connect.
"""

from __future__ import annotations

import asyncio
import os
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, List

_MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"
_thread_local = threading.local()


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
def _thread_conn(database_url: str) -> Iterator[sqlite3.Connection]:
    """Return a thread-local connection, creating it once per thread."""
    key = threading.get_ident()
    if not hasattr(_thread_local, "connections"):
        _thread_local.connections = {}
    if key not in _thread_local.connections:
        _thread_local.connections[key] = _connect(database_url)
    yield _thread_local.connections[key]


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
        # ``executescript`` implicitly commits any pending transaction and does
        # not leave one open, so migrations must run outside of an explicit
        # BEGIN/COMMIT block.
        for migration_file in migration_files:
            sql = migration_file.read_text(encoding="utf-8")
            conn.executescript(sql)

    async def execute(self, *args, **kwargs):
        await self._ensure_connected()
        assert self._conn is not None
        return await asyncio.to_thread(self._conn.execute, *args, **kwargs)

    async def execute_in_transaction(self, func):
        """Run ``func(conn)`` inside an immediate transaction on the calling thread.

        A new thread-local connection is used so SQLite cross-thread sharing
        restrictions are never violated. ``func`` receives a connection that
        already has ``BEGIN IMMEDIATE`` started.
        """
        async with self._lock:
            with _thread_conn(self._database_url) as conn:
                return await asyncio.to_thread(self._run_transaction, conn, func)

    def _run_transaction(self, conn: sqlite3.Connection, func) -> Any:
        """Run ``func(conn)`` inside an immediate transaction on the given connection.

        The caller (``execute_in_transaction``) provides a thread-local connection.
        This simply wraps the call in BEGIN/COMMIT/ROLLBACK using the provided conn.
        """
        conn.execute("BEGIN IMMEDIATE")
        try:
            result = func(conn)
            conn.execute("COMMIT")
            return result
        except Exception:
            conn.execute("ROLLBACK")
            raise

    async def close(self) -> None:
        if self._conn is not None:
            await asyncio.to_thread(self._conn.close)
            self._conn = None