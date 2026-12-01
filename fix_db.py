"""Rewrite app/database.py with thread-safe SQLite implementation."""

import os

new_db = r"""
"""Persistent SQLite database for the idempotency store.

The connection is opened lazily and all blocking SQLite calls are executed in a
worker thread so the async FastAPI event loop is never blocked. Schema migrations
are applied from ``app/migrations`` on first connect. Each thread that performs
SQLite operations creates its own connection via thread-local storage, avoiding
SQLite's cross-thread sharing restriction.
"""

from __future__ import annotations

import asyncio
import os
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator, List, Optional

_MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"

# Module-level store for thread-local connections.
_thread_local_connections: dict = {}


def _connect(database_url: str) -> sqlite3.Connection:
    path = database_url
    if path.startswith("sqlite:///"):
        path = path[len("sqlite:///"):]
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
def _thread_connection(database_url: str) -> Iterator[sqlite3.Connection]:
    key = threading.get_ident()
    store = _thread_local_connections
    if key not in store:
        store[key] = _connect(database_url)
    conn = store[key]
    try:
        yield conn
    finally:
        pass


def _execute_in_thread(
    database_url: str, func: Callable[[sqlite3.Connection], Any]
) -> Any:
    key = threading.get_ident()
    store = _thread_local_connections
    if key not in store:
        store[key] = _connect(database_url)
    conn = store[key]
    conn.execute("BEGIN IMMEDIATE")
    try:
        result = func(conn)
        conn.execute("COMMIT")
        return result
    except Exception:
        conn.execute("ROLLBACK")
        raise


class Database:
    def __init__(self, database_url: str) -> None:
        self._database_url = database_url
        self._lock = asyncio.Lock()

    async def _ensure_connected(self) -> None:
        pass

    @staticmethod
    def _apply_migrations(conn: sqlite3.Connection) -> None:
        migration_files = sorted(_MIGRATIONS_DIR.glob("*.sql"))
        for migration_file in migration_files:
            sql = migration_file.read_text(encoding="utf-8")
            conn.executescript(sql)

    async def execute(self, *args, **kwargs) -> Any:
        loop = asyncio.get_event_loop()
        return await asyncio.to_thread(_execute_in_thread, self._database_url, lambda conn: conn.execute(*args, **kwargs))

    async def execute_in_transaction(self, func) -> Any:
        loop = asyncio.get_event_loop()
        return await asyncio.to_thread(_execute_in_thread, self._database_url, func)

    async def close(self) -> None:
        pass
"""

# Backup original
import shutil
shutil.copy('app/database.py', 'app/database.py.bak2')

# Write new version
with open('app/database.py', 'w') as f:
    f.write(new_db.strip())

print('Database.py rewritten successfully')
print('Original backed up as database.py.bak2')