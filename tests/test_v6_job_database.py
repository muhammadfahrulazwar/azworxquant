"""Finding 3.1: mutable job DB transaction boundaries, no external services."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
from threading import Event, Lock, current_thread
import unittest
from unittest.mock import patch

from azworxquant.v6 import job_database as jobs


class JobDatabaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name).resolve() / "jobs.sqlite"
        with jobs.job_connection(self.path) as db:
            db.execute("CREATE TABLE fixture (value INTEGER NOT NULL)")
            db.execute("INSERT INTO fixture VALUES (0)")

    def test_exclusive_write_and_reader_are_serialized_through_commit(self):
        entered, reader_arrived, release = Event(), Event(), Event()
        lock = Lock()

        class ObservedLock:
            def __enter__(self):
                if current_thread().name.startswith("job-reader"):
                    reader_arrived.set()
                lock.acquire()

            def __exit__(self, *_):
                lock.release()

        def writer():
            with jobs.job_connection(self.path, timeout=0) as db:
                db.execute("BEGIN EXCLUSIVE")
                db.execute("UPDATE fixture SET value=1")
                entered.set()
                if not release.wait(10):
                    raise TimeoutError("fixture release")

        def reader():
            with jobs.job_connection(self.path, readonly=True, timeout=0) as db:
                return db.execute("SELECT value FROM fixture").fetchone()[0]

        with patch.object(jobs, "_LOCK", ObservedLock()), \
                ThreadPoolExecutor(1, thread_name_prefix="job-writer") as a, \
                ThreadPoolExecutor(1, thread_name_prefix="job-reader") as b:
            write = a.submit(writer)
            try:
                self.assertTrue(entered.wait(10))
                # Independent raw connection demonstrates why an overlapping
                # read can fail. timeout=0 is a fixture, not production policy.
                with closing(sqlite3.connect(self.path, timeout=0)) as raw:
                    with self.assertRaises(sqlite3.OperationalError) as error:
                        raw.execute("SELECT value FROM fixture").fetchone()
                    self.assertIn("locked", str(error.exception).lower())
                read = b.submit(reader)
                self.assertTrue(reader_arrived.wait(10))
                self.assertFalse(read.done())
            finally:
                release.set()
            write.result(timeout=10)
            self.assertEqual(read.result(timeout=10), 1)

    def test_rollback_and_lock_release(self):
        with self.assertRaisesRegex(RuntimeError, "fixture"):
            with jobs.job_connection(self.path) as db:
                db.execute("UPDATE fixture SET value=9")
                raise RuntimeError("fixture")
        with jobs.job_connection(self.path, readonly=True) as db:
            self.assertEqual(db.execute("SELECT value FROM fixture").fetchone()[0], 0)
        with jobs.job_connection(self.path) as db:
            db.execute("UPDATE fixture SET value=2")

    def test_job_submission_rolls_back_if_queued_event_cannot_be_written(self):
        from azworxquant.v6.terminal_jobs import Jobs

        manager = Jobs(self.path.parent / "terminal")
        self.addCleanup(manager.close)
        manager.db("""CREATE TRIGGER reject_queued_event BEFORE INSERT ON job_events
                      WHEN NEW.stage = 'queued'
                      BEGIN SELECT RAISE(ABORT, 'fixture: event write failed'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "event write failed"):
            manager.submit({"kind": "backtest", "dataset": "xauusd-fixture",
                            "strategy": "S1", "engine": "stdlib-reference"})
        self.assertEqual(manager.list(), [])
        self.assertFalse(any(path.is_dir() for path in manager.root.iterdir()))

    def test_readonly_does_not_create_or_write(self):
        missing = self.path.with_name("missing.sqlite")
        with self.assertRaises(sqlite3.OperationalError):
            with jobs.job_connection(missing, readonly=True):
                pass
        self.assertFalse(missing.exists())
        with jobs.job_connection(self.path, readonly=True) as db:
            self.assertEqual(db.execute("PRAGMA query_only").fetchone()[0], 1)
            self.assertEqual(db.execute("PRAGMA trusted_schema").fetchone()[0], 0)
            with self.assertRaises(sqlite3.OperationalError):
                db.execute("UPDATE fixture SET value=9")

    def test_concurrent_read_write_stress(self):
        def writer():
            for _ in range(25):
                with jobs.job_connection(self.path, timeout=0) as db:
                    db.execute("UPDATE fixture SET value=value+1")

        def reader():
            values = []
            for _ in range(25):
                with jobs.job_connection(self.path, readonly=True, timeout=0) as db:
                    values.append(db.execute("SELECT value FROM fixture").fetchone()[0])
            self.assertEqual(values, sorted(values))

        with ThreadPoolExecutor(4) as pool:
            futures = [pool.submit(f) for f in (writer, reader, writer, reader)]
            for future in futures:
                future.result(timeout=30)
        with jobs.job_connection(self.path, readonly=True) as db:
            self.assertEqual(db.execute("SELECT value FROM fixture").fetchone()[0], 50)
