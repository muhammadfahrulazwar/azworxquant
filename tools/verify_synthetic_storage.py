"""Deterministic offline storage/serialization capacity check; no market data."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import random
import sqlite3
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
import tracemalloc

from azworxquant.v6.job_database import job_connection


def verify(size: int) -> dict:
    if type(size) is not int or not 1 <= size <= 10000:
        raise ValueError("invalid synthetic record count")
    rng = random.Random(63)
    rows = [(i, json.dumps({"sequence": i, "fixture": rng.randrange(100000)},
                           sort_keys=True, separators=(",", ":"))) for i in range(size)]
    expected = sha256("\n".join(payload for _, payload in rows).encode()).hexdigest()
    with TemporaryDirectory() as tmp:
        database = Path(tmp).resolve() / "fixture.sqlite"
        start = perf_counter()
        tracemalloc.start()
        try:
            with job_connection(database) as db:
                db.execute("CREATE TABLE fixture (seq INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
                db.executemany("INSERT INTO fixture VALUES (?, ?)", rows)
            with job_connection(database, readonly=True) as db:
                stored = db.execute("SELECT seq,payload FROM fixture ORDER BY seq").fetchall()
                integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
            digest = sha256("\n".join(payload for _, payload in stored).encode()).hexdigest()
            if stored != rows or digest != expected or integrity != "ok":
                raise RuntimeError("synthetic serialization integrity failure")
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        return {"records": size, "seed": 63, "sha256": digest,
                "integrity": integrity, "database_bytes": database.stat().st_size,
                "elapsed_seconds": round(perf_counter() - start, 6), "python_peak_bytes": peak}


def main() -> None:
    results = []
    for size in (100, 1000, 10000):
        first, second = verify(size), verify(size)
        if first["sha256"] != second["sha256"]:
            raise RuntimeError("synthetic reproducibility failure")
        results.extend((first, second))
    print(json.dumps({"python": sys.version.split()[0], "platform": platform.system(),
                      "sqlite": sqlite3.sqlite_version, "scope": "synthetic-storage-only",
                      "measurements": results}, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
