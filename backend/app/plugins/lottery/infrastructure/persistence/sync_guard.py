import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from uuid import uuid4

from sqlalchemy.orm import Session

from app.shared.exceptions.base import AppError
from app.shared.exceptions.codes import ErrorCode


def _reserve(connection: sqlite3.Connection) -> None:
    try:
        connection.execute("BEGIN IMMEDIATE")
    except sqlite3.OperationalError as exc:
        if (exc.sqlite_errorcode & 0xFF) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            raise
        raise AppError(
            ErrorCode.lottery_sync_already_running, "A DLT sync run is already running.", 409
        ) from exc


@contextmanager
def draw_sync_guard(db: Session) -> Iterator[str | None]:
    """Hold a process-owned lock beside the shared SQLite database, not on application data."""
    if db.get_bind().dialect.name != "sqlite":
        yield None
        return
    databases = db.connection().exec_driver_sql("PRAGMA database_list")
    filename = next(row[2] for row in databases if row[1] == "main")
    if not filename:  # An in-memory database cannot contain rows from a crashed process.
        yield None
        return

    guard_path = Path(filename).with_name(Path(filename).name + ".dlt-sync-lock.sqlite")
    with closing(sqlite3.connect(guard_path, timeout=0, isolation_level=None)) as guard:
        _reserve(guard)
        if not guard.execute("SELECT 1 FROM sqlite_master WHERE name = 'lock_identity'").fetchone():
            guard.execute("CREATE TABLE lock_identity (id TEXT NOT NULL)")
            guard.execute("INSERT INTO lock_identity VALUES (?)", (uuid4().hex,))
            guard.commit()
            _reserve(guard)
        identity, = guard.execute("SELECT id FROM lock_identity").fetchone()
        # Closing the connection releases the reservation even if the process exits abruptly.
        yield identity
