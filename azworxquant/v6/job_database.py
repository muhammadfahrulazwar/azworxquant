"""Connection policy for the mutable terminal job database only.

Serialize same-process supervisor and accounting transactions through close.
The Orchestrator status endpoint can read a WAL snapshot without waiting for
a supervisor or accounting transaction to release the process lock.
"""
from contextlib import closing, contextmanager, nullcontext
from pathlib import Path
import sqlite3
from threading import Lock
from typing import Iterator

_LOCK = Lock()


@contextmanager
def job_connection(database: Path, *, readonly: bool = False,
                   timeout: float = 3, snapshot: bool = False) -> Iterator[sqlite3.Connection]:
    if snapshot and not readonly:
        raise ValueError("job snapshots are read-only")
    with nullcontext() if snapshot else _LOCK:
        target = database.as_uri() + "?mode=ro" if readonly else database
        with closing(sqlite3.connect(target, uri=readonly, timeout=timeout)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            if readonly:
                db.execute("PRAGMA query_only=ON")
                if snapshot and db.execute("PRAGMA journal_mode").fetchone()[0] != "wal":
                    raise ValueError("job snapshots require WAL")
                yield db
            else:
                # Leave durability independent of SQLite's compiled WAL defaults.
                db.execute("PRAGMA synchronous=FULL")
                with db:
                    yield db
