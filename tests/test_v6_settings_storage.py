"""V6.3 V62-05: synthetic settings persistence and failure boundaries."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile
from threading import Barrier, Event
import unittest
from unittest.mock import patch

from azworxquant.v6 import settings_storage as storage


class SettingsStorageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "settings.json"
        self.old = '{"risk":{"fixture":"old"},"connector":"old"}'
        self.path.write_text(self.old, encoding="utf-8")

    def test_replace_failure_leaves_old_bytes(self):
        with patch.object(storage.os, "replace", side_effect=OSError("fixture failure")):
            with self.assertRaisesRegex(storage.SettingsPersistError, "^settings_persist_failed$"):
                storage.mutate_settings(self.path, lambda raw: {**raw, "connector": "new"})
        self.assertEqual(self.path.read_text(encoding="utf-8"), self.old)
        self.assertEqual(list(self.path.parent.glob("*.tmp")), [])

    def test_fsync_failure_leaves_old_bytes(self):
        with patch.object(storage.os, "fsync", side_effect=OSError("fixture failure")):
            with self.assertRaises(storage.SettingsPersistError):
                storage.mutate_settings(self.path, lambda raw: {**raw, "connector": "new"})
        self.assertEqual(self.path.read_text(encoding="utf-8"), self.old)
        self.assertEqual(list(self.path.parent.glob("*.tmp")), [])

    def test_corrupt_file_is_not_overwritten(self):
        for text in ("{broken", "[]"):
            with self.subTest(text=text):
                self.path.write_text(text, encoding="utf-8")
                with self.assertRaises(storage.SettingsReadError):
                    storage.mutate_settings(self.path, lambda raw: {"connector": "new"})
                self.assertEqual(self.path.read_text(encoding="utf-8"), text)

    def test_noop_preserves_bytes(self):
        self.assertFalse(storage.mutate_settings(self.path, lambda raw: None))
        self.assertEqual(self.path.read_text(encoding="utf-8"), self.old)

    def test_lock_spans_transform(self):
        entered, release = Event(), Event()

        def first(raw):
            entered.set()
            if not release.wait(10):
                raise TimeoutError("test release")
            return {**raw, "connector": "new"}

        with ThreadPoolExecutor(max_workers=2) as pool:
            a = pool.submit(storage.mutate_settings, self.path, first)
            try:
                self.assertTrue(entered.wait(10))
                acquired = storage._LOCK.acquire(blocking=False)
                if acquired:
                    storage._LOCK.release()
                self.assertFalse(acquired, "read/modify/write lock must span transform")
                b = pool.submit(storage.mutate_settings, self.path, lambda raw: {**raw, "risk": {"fixture": "new"}})
            finally:
                release.set()
            self.assertTrue(a.result(timeout=10))
            self.assertTrue(b.result(timeout=10))
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")),
                         {"connector": "new", "risk": {"fixture": "new"}})

    def test_parallel_updates_preserve_each_counter(self):
        start = Barrier(4)

        def writer(index):
            key = f"writer-{index}"
            start.wait(timeout=10)
            for _ in range(15):
                storage.mutate_settings(self.path, lambda raw: {**raw, key: raw.get(key, 0) + 1})

        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = [pool.submit(writer, i) for i in range(4)]
            for future in futures:
                future.result(timeout=30)
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual({k: data[k] for k in (f"writer-{i}" for i in range(4))},
                         {f"writer-{i}": 15 for i in range(4)})
        self.assertEqual(data["risk"], {"fixture": "old"})
