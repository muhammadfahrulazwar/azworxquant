"""D07 explicit recovery after controlled process interruption, no power-loss claim."""
from importlib.util import find_spec
import json
from multiprocessing import get_context
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

CORRUPT = b'{"risk":{"max_drawdown_pct":"5","max_position_pct":NaN},"ai_api_key":"fixture-private"}'
LIMITS = {"max_drawdown_pct": "5", "max_position_pct": "20",
          "max_aggregate_exposure_pct": "50", "stop_loss_pct": "0.01", "take_profit_pct": "0.02"}


def _interrupted_repair(root, operation):
    from azworxquant.v6 import settings_recovery as recovery
    if operation == "marker":
        original = Path.unlink

        def crash(path, *args, **kwargs):
            if path.name == recovery.MARKER:
                os._exit(73)
            return original(path, *args, **kwargs)

        with patch.object(Path, "unlink", crash):
            recovery.recover_settings(root)
    else:
        original = getattr(recovery.os, operation)

        def crash(*args, **kwargs):
            original(*args, **kwargs)
            os._exit(73)

        with patch.object(recovery.os, operation, crash):
            recovery.recover_settings(root)


class InterruptedRecoveryTests(unittest.TestCase):
    def setUp(self):
        if find_spec("fastapi") is None or find_spec("uvicorn") is None:
            if os.getenv("AQ_REQUIRE_TERMINAL") == "1":
                self.fail("pinned terminal dependencies required")
            self.skipTest("optional terminal dependencies unavailable")
        from azworxquant.v6 import settings_recovery
        self.recovery = settings_recovery

    def make_workspace(self, root):
        r = self.recovery
        original, candidate, backup, marker = (root / name for name in
                                                (r.SETTINGS, r.CANDIDATE, r.BACKUP, r.MARKER))
        original.write_bytes(CORRUPT)
        candidate.write_text(json.dumps({"risk": LIMITS}), encoding="utf-8")
        with r.acquire_workspace_owner(root):
            self.assertEqual(r.startup_recovery_status(root)["status"], "recovery_read_only")
        return original, candidate, backup, marker

    def test_explicit_resume_after_each_interrupted_operation(self):
        r = self.recovery
        ctx = get_context("spawn")
        for operation in ("fsync", "link", "replace", "marker"):
            with self.subTest(operation=operation), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                original, candidate, backup, marker = self.make_workspace(root)
                child = ctx.Process(target=_interrupted_repair, args=(root, operation))
                child.start()
                try:
                    child.join(15)
                    self.assertEqual(child.exitcode, 73)
                finally:
                    if child.is_alive():
                        child.terminate()
                        child.join(10)
                    child.close()
                self.assertTrue(marker.exists())
                with r.acquire_workspace_owner(root):
                    self.assertEqual(r.startup_recovery_status(root)["status"], "recovery_read_only")
                if operation in ("fsync", "link"):
                    self.assertEqual(original.read_bytes(), CORRUPT)
                else:
                    self.assertEqual(json.loads(original.read_bytes()), {"risk": LIMITS})
                if backup.exists():
                    self.assertEqual(backup.read_bytes(), CORRUPT)
                r.recover_settings(root)
                self.assertEqual(backup.read_bytes(), CORRUPT)
                self.assertEqual(json.loads(original.read_bytes()), {"risk": LIMITS})
                self.assertFalse(marker.exists())
                with r.acquire_workspace_owner(root):
                    self.assertEqual(r.startup_recovery_status(root), {})
                with self.assertRaisesRegex(ValueError, "^settings_recovery_failed$"):
                    r.recover_settings(root)

    def test_replaced_file_requires_exact_candidate_and_original_backup(self):
        r = self.recovery
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            original, candidate, backup, marker = self.make_workspace(root)
            unlink = Path.unlink

            def fail(path, *args, **kwargs):
                if path == marker:
                    raise OSError("fixture interruption")
                return unlink(path, *args, **kwargs)

            with patch.object(Path, "unlink", fail):
                with self.assertRaisesRegex(ValueError, "^settings_recovery_failed$"):
                    r.recover_settings(root)
            installed = original.read_bytes()
            candidate.write_text(json.dumps({"risk": {**LIMITS, "max_position_pct": "19"}}),
                                 encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "^settings_recovery_failed$"):
                r.recover_settings(root)
            self.assertEqual(original.read_bytes(), installed)
            self.assertEqual(backup.read_bytes(), CORRUPT)
            self.assertTrue(marker.exists())
            candidate.write_bytes(installed)
            backup.write_bytes(b"wrong original")
            with self.assertRaisesRegex(ValueError, "^settings_recovery_failed$"):
                r.recover_settings(root)
            self.assertEqual(backup.read_bytes(), b"wrong original")
            self.assertTrue(marker.exists())
