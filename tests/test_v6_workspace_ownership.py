"""CR-03: fail-fast ownership and exception-safe release, synthetic workspace only."""
from multiprocessing import get_context
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from azworxquant.v6.terminal_jobs import Jobs


def _owner_process(path, ready, release):
    manager = Jobs(path)
    try:
        ready.set()
        if not release.wait(10):
            raise TimeoutError('fixture release')
    finally:
        manager.close()


def _close_and_hold_process(path, ready, release, closed, exit_allowed):
    manager = Jobs(path)
    try:
        ready.set()
        if not release.wait(10):
            raise TimeoutError("fixture release")
    finally:
        manager.close()
    closed.set()
    if not exit_allowed.wait(10):
        raise TimeoutError("fixture exit")


class WorkspaceOwnershipTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def test_init_failure_does_not_hold_owner_through_traceback(self):
        retained = []
        with patch.object(Jobs, 'db', side_effect=sqlite3.OperationalError('fixture init failure')):
            try:
                Jobs(self.root)
            except sqlite3.OperationalError as error:
                retained.append(error)
            else:
                self.fail('initialization unexpectedly succeeded')
        try:
            manager = Jobs(self.root)
            manager.close()
        finally:
            retained.clear()

    def test_close_failure_releases_owner_after_worker_shutdown(self):
        manager = Jobs(self.root)
        try:
            with patch.object(manager, 'db', side_effect=sqlite3.OperationalError('fixture close failure')):
                with self.assertRaisesRegex(sqlite3.OperationalError, 'fixture close failure'):
                    manager.close()
            replacement = Jobs(self.root)
            replacement.close()
        finally:
            if not manager._owner.closed:
                manager._owner.close()

    def test_second_process_rejected_until_first_releases(self):
        ctx = get_context('spawn')
        ready, release = ctx.Event(), ctx.Event()
        proc = ctx.Process(target=_owner_process, args=(self.root, ready, release))
        proc.start()
        try:
            self.assertTrue(ready.wait(10))
            lock = self.root / '.owner.lock'
            self.assertTrue(lock.exists())
            with self.assertRaisesRegex(ValueError, '^terminal already owns this workspace$'):
                Jobs(self.root)
            self.assertTrue(lock.exists())
            release.set()
            proc.join(10)
            self.assertEqual(proc.exitcode, 0)
            manager = Jobs(self.root)
            manager.close()
            self.assertTrue(lock.exists())
        finally:
            release.set()
            if proc.is_alive():
                proc.terminate()
            proc.join(10)
            proc.close()


    def test_reacquire_after_close_while_owner_process_still_alive(self):
        ctx = get_context("spawn")
        for _ in range(3):
            ready, release, closed, exit_allowed = (ctx.Event() for _ in range(4))
            proc = ctx.Process(target=_close_and_hold_process,
                               args=(self.root, ready, release, closed, exit_allowed))
            proc.start()
            try:
                self.assertTrue(ready.wait(10))
                with self.assertRaisesRegex(ValueError, "^terminal already owns this workspace$"):
                    Jobs(self.root)
                release.set()
                self.assertTrue(closed.wait(10))
                self.assertTrue(proc.is_alive())
                # No retry: handle close must release ownership before process exit.
                replacement = Jobs(self.root)
                replacement.close()
                exit_allowed.set()
                proc.join(10)
                self.assertEqual(proc.exitcode, 0)
            finally:
                release.set()
                exit_allowed.set()
                if proc.is_alive():
                    proc.terminate()
                proc.join(10)
                proc.close()
