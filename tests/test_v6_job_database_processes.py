"""Finding 3.1: cross-process SQLite contention and recovery (synthetic only)."""
from multiprocessing import get_context
from pathlib import Path
import sqlite3
import tempfile
import unittest

from azworxquant.v6.job_database import job_connection


def _exclusive_writer(path, entered, release):
    with job_connection(path, timeout=0) as db:
        db.execute('BEGIN EXCLUSIVE')
        db.execute('UPDATE fixture SET value=1')
        entered.set()
        if not release.wait(10):
            raise TimeoutError('fixture release')


def _counter_writer(path, start):
    if not start.wait(10):
        raise TimeoutError('fixture start')
    for _ in range(20):
        with job_connection(path) as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('UPDATE fixture SET value=value+1')


def _counter_reader(path, start):
    if not start.wait(10):
        raise TimeoutError('fixture start')
    last = 0
    for _ in range(20):
        with job_connection(path, readonly=True) as db:
            value = db.execute('SELECT value FROM fixture').fetchone()[0]
            if value < last:
                raise ValueError('committed value regressed')
            last = value


class JobDatabaseProcessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name).resolve() / 'jobs.sqlite'
        self.ctx = get_context('spawn')
        with job_connection(self.path) as db:
            db.execute('CREATE TABLE fixture (value INTEGER NOT NULL)')
            db.execute('INSERT INTO fixture VALUES (0)')

    def _start(self, target, args):
        proc = self.ctx.Process(target=target, args=args)
        proc.start()
        self.addCleanup(self._cleanup, proc)
        return proc

    @staticmethod
    def _cleanup(proc):
        if proc.is_alive():
            proc.terminate()
        proc.join(10)
        proc.close()

    def _value(self):
        with job_connection(self.path, readonly=True) as db:
            return db.execute('SELECT value FROM fixture').fetchone()[0]

    def test_deliberate_lock_rejection_then_committed_read(self):
        entered, release = self.ctx.Event(), self.ctx.Event()
        writer = self._start(_exclusive_writer, (self.path, entered, release))
        try:
            self.assertTrue(entered.wait(10))
            with self.assertRaises(sqlite3.OperationalError) as error:
                with job_connection(self.path, readonly=True, timeout=0) as db:
                    db.execute('SELECT value FROM fixture').fetchone()
            self.assertEqual(error.exception.sqlite_errorcode, sqlite3.SQLITE_BUSY)
        finally:
            release.set()
        writer.join(10)
        self.assertEqual(writer.exitcode, 0)
        self.assertEqual(self._value(), 1)

    def test_abrupt_writer_exit_rolls_back(self):
        entered, release = self.ctx.Event(), self.ctx.Event()
        writer = self._start(_exclusive_writer, (self.path, entered, release))
        self.assertTrue(entered.wait(10))
        writer.terminate()
        writer.join(10)
        self.assertIsNotNone(writer.exitcode)
        self.assertNotEqual(writer.exitcode, 0)
        self.assertEqual(self._value(), 0)
        with job_connection(self.path) as db:
            db.execute('UPDATE fixture SET value=2')
        self.assertEqual(self._value(), 2)

    def test_spawn_read_write_stress(self):
        start = self.ctx.Event()
        processes = [self._start(target, (self.path, start))
                     for target in (_counter_writer, _counter_writer, _counter_reader, _counter_reader)]
        start.set()
        for proc in processes:
            proc.join(20)
            self.assertEqual(proc.exitcode, 0)
        self.assertEqual(self._value(), 40)
