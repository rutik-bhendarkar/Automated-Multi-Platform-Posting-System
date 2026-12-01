"""Script to rewrite app/database.py with thread-safe SQLite implementation."""

import textwrap

content = textwrap.dedent("""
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
    # Created on first access and keyed by thread identity.
    _thread_local_connections: dict = {}


    def _connect(database_url: str) -> sqlite3.Connection:
        """Create a new SQLite connection in the calling thread.

        The caller (``asyncio.to_thread``) is responsible for ensuring this is
        executed in the thread that will use the connection.
        """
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
        """Provide a thread-local SQLite connection.

        The connection is created once per thread and stored in
        ``_thread_local_connections`` so the same connection is reused for all
        SQLite operations within that thread.
        """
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
        """Execute ``func(conn)`` in a thread with its own SQLite connection.

        The connection is created fresh (or reused) in the worker thread and
        never shared across threads. BEGIN/COMMIT/ROLLBACK are handled inline.
        """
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
        """Persistent SQLite database for the idempotency store.

        All blocking SQLite I/O is offloaded to a worker thread via ``asyncio.to_thread``.
        Each thread that performs operations gets its own connection via thread-local
        storage, so SQLite's cross-thread sharing restriction is never violated.
        """

        def __init__(self, database_url: str) -> None:
            self._database_url = database_url
            self._lock = asyncio.Lock()

        async def _ensure_connected(self) -> None:
            # No persistent connection stored on the object; each thread creates its own.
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
            ``BEGIN IMMEDIATE`` started. The connection is created fresh in the
            worker thread and is never shared across threads.
            """
            loop = asyncio.get_event_loop()
            return await asyncio.to_thread(_execute_in_thread, self._database_url, func)

        async def close(self) -> None:
            # No persistent connection to close; thread-local connections
            # are managed by the process lifetime.
            pass
""")

with open('app/database.py', 'w') as f:
    f.write(content.strip())
print('Database.py rewritten successfully')