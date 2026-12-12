"""Connection policy for the mutable terminal job database only.

Serialize same-process supervisor and accounting transactions through close.
SQLite still arbitrates other processes; ownership locks and immutable evidence
readers must not use this helper.
"""
from contextlib import closing, contextmanager
from pathlib import Path
import sqlite3
from threading import Lock
from typing import Iterator

_LOCK = Lock()


@contextmanager
def job_connection(database: Path, *, readonly: bool = False,
                   timeout: float = 3) -> Iterator[sqlite3.Connection]:
    with _LOCK:
        target = database.as_uri() + "?mode=ro" if readonly else database
        with closing(sqlite3.connect(target, uri=readonly, timeout=timeout)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            if readonly:
                db.execute("PRAGMA query_only=ON")
                yield db
            else:
                with db:
                    yield db
