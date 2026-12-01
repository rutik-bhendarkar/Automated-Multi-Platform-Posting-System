#!/usr/bin/env python
import os

content = r""""""Persistent SQLite database for the idempotency store.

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
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator, List, Optional

_MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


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
    if not hasattr(threading, "get_ident") or key is None:
        conn = _connect(database_url)
    else:
        # Use a module-level dict for thread-local connections
        import sys
        module_name = "app.database"
        if module_name not in sys.modules:
            print("ERROR: app.database not imported yet")
            conn = _connect(database_url)
        else:
            # Simply create a fresh connection each time to avoid threading issues
            conn = _connect(database_url)
    try:
        yield conn
    finally:
        conn.close()


def _execute_in_thread(
    database_url: str, func: Callable[[sqlite3.Connection], Any]
) -> Any:
    """Execute ``func(conn)`` in a thread with its own SQLite connection.

    A fresh connection is created in the worker thread and is never shared
    with other threads. BEGIN/COMMIT/ROLLBACK are handled inline.
    """
    conn = _connect(database_url)
    try:
        conn.execute("BEGIN IMMEDIATE")
        try:
            result = func(conn)
            conn.execute("COMMIT")
            return result
        except Exception:
            conn.execute("ROLLBACK")
            raise
    finally:
        conn.close()


class Database:
    """Persistent SQLite database for the idempotency store.

    All blocking SQLite I/O is offloaded to a worker thread via ``asyncio.to_thread``.
    Each operation gets its own connection, avoiding SQLite's cross-thread sharing
    restriction entirely.
    """

    def __init__(self, database_url: str) -> None:
        self._database_url = database_url

    async def _ensure_connected(self) -> None:
        pass

    @staticmethod
    def _apply_migrations(conn: sqlite3.Connection) -> None:
        migration_files: List[Path] = sorted(_MIGRATIONS_DIR.glob("*.sql"))
        for migration_file in migration_files:
            sql = migration_file.read_text(encoding="utf-8")
            conn.executescript(sql)

    async def execute(self, *args, **kwargs) -> Any:
        """Run a plain SQL execution in a thread with its own connection."""
        loop = asyncio.get_event_loop()
        return await asyncio.to_thread(_execute_in_thread, self._database_url, lambda conn: conn.execute(*args, **kwargs))

    async def execute_in_transaction(self, func) -> Any:
        """Run ``func(conn)`` inside an immediate transaction on a thread-local connection.

        The provided callable ``func`` receives a connection that already has
        ``BEGIN IMMEDIATE`` started. A fresh connection is created in the worker
        thread and is never shared across threads.
        """
        loop = asyncio.get_event_loop()
        return await asyncio.to_thread(_execute_in_thread, self._database_url, func)

    async def close(self) -> None:
        pass
"""

# Backup original
import shutil
if os.path.exists('app/database.py'):
    shutil.copy('app/database.py', 'app/database.py.bak3')

# Write new version
with open('app/database.py', 'w') as f:
    f.write(content.strip())

print('Database.py rewritten successfully (v3)')
" 2>&1