"""D07 local recovery, fail-closed API and preservation of original settings."""
import json
import os
from importlib.util import find_spec
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.request import Request
from urllib.error import HTTPError

if __package__:
    from .test_v6_mission18 import Client, live, require_terminal
else:
    from test_v6_mission18 import Client, live, require_terminal


LIMITS = {"max_drawdown_pct": "5", "max_position_pct": "20",
          "max_aggregate_exposure_pct": "50", "stop_loss_pct": "0.01", "take_profit_pct": "0.02"}
CORRUPT = b'{"risk":{"max_drawdown_pct":"5","max_position_pct":NaN},"ai_api_key":"fixture-private"}'


class SettingsRecoveryTests(unittest.TestCase):
    def setUp(self):
        require_terminal()
        from azworxquant.v6 import settings_recovery as recovery
        self.recovery = recovery
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.workspace = self.root / "jobs"
        self.workspace.mkdir()
        self.original = self.workspace / recovery.SETTINGS
        self.candidate = self.workspace / recovery.CANDIDATE
        self.backup = self.workspace / recovery.BACKUP
        self.marker = self.workspace / recovery.MARKER
        self.original.write_bytes(CORRUPT)
        self.candidate.write_text(json.dumps({"risk": LIMITS}), encoding="utf-8")

    def test_recovery_startup_does_not_initialize_operational_components(self):
        from azworxquant.v6 import terminal
        with patch.object(terminal, "seed_fixture", side_effect=AssertionError("macro started")) as seed, \
                patch.object(terminal, "Jobs", side_effect=AssertionError("jobs started")) as jobs:
            app = terminal.create_app(self.workspace, port=8765, bootstrap_token="fixture-launch-token-123456",
                                      external_authorized=True, paid_authorized=True)
        seed.assert_not_called()
        jobs.assert_not_called()
        self.assertTrue(app.state.settings_recovery)
        self.assertFalse(app.state.external_authorized)
        routes = {route.path for route in app.routes}
        self.assertIn("/api/v1/settings-recovery", routes)
        self.assertNotIn("/api/trading/autonomous/start", routes)
        self.assertNotIn("/api/v1/providers/connect", routes)
        self.assertEqual(self.original.read_bytes(), CORRUPT)
        self.assertEqual({p.name for p in self.workspace.iterdir()},
                         {self.recovery.SETTINGS, self.recovery.CANDIDATE, self.recovery.MARKER, ".owner.lock"})

    def test_invalid_replacements_and_existing_backup_cannot_overwrite(self):
        for payload in ({"risk": {}}, {"risk": {**LIMITS, "max_drawdown_pct": "6"}},
                        {"risk": LIMITS, "ai_api_key": "fixture-secret"},
                        {"risk": LIMITS, "ai_base_url": "http://localhost/v1?fixture=x"}):
            with self.subTest(case=len(payload)):
                self.candidate.write_text(json.dumps(payload), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "^settings_recovery_failed$"):
                    self.recovery.recover_settings(self.workspace)
                self.assertEqual(self.original.read_bytes(), CORRUPT)
                self.assertFalse(self.backup.exists())
        self.candidate.write_text(json.dumps({"risk": LIMITS}), encoding="utf-8")
        self.backup.write_bytes(b"existing backup")
        with self.assertRaisesRegex(ValueError, "^settings_recovery_failed$"):
            self.recovery.recover_settings(self.workspace)
        self.assertEqual(self.backup.read_bytes(), b"existing backup")
        self.assertEqual(self.original.read_bytes(), CORRUPT)

    def test_replace_failure_preserves_original_and_backup(self):
        with patch.object(self.recovery.os, "replace", side_effect=OSError("fixture")):
            with self.assertRaisesRegex(ValueError, "^settings_recovery_failed$"):
                self.recovery.recover_settings(self.workspace)
        self.assertEqual(self.original.read_bytes(), CORRUPT)
        self.assertEqual(self.backup.read_bytes(), CORRUPT)
        self.assertFalse(list(self.workspace.glob(".settings-recovery.*.tmp")))

    def test_latch_survives_missing_or_substituted_file_and_owner_conflict(self):
        from azworxquant.v6 import terminal
        from azworxquant.v6.terminal_jobs import acquire_workspace_owner

        def construct():
            return terminal.create_app(self.workspace, port=8765,
                                       bootstrap_token="fixture-launch-token-123456")

        self.assertTrue(construct().state.settings_recovery)
        marker = self.marker.read_bytes()
        self.original.unlink()
        self.assertTrue(construct().state.settings_recovery)
        self.original.write_text(json.dumps({"risk": LIMITS}), encoding="utf-8")
        self.assertTrue(construct().state.settings_recovery)
        with self.assertRaisesRegex(ValueError, "^settings_recovery_failed$"):
            self.recovery.recover_settings(self.workspace)
        self.assertEqual(self.marker.read_bytes(), marker)
        self.assertFalse(self.backup.exists())
        self.assertFalse((self.workspace / "paper_trading.sqlite3").exists())
        self.original.write_bytes(CORRUPT)
        with acquire_workspace_owner(self.workspace):
            with self.assertRaisesRegex(ValueError, "^terminal already owns this workspace$"):
                construct()
        self.recovery.recover_settings(self.workspace)
        self.assertFalse(self.marker.exists())
        self.assertEqual(self.backup.read_bytes(), CORRUPT)
        self.assertFalse(construct().state.settings_recovery)

    def test_live_auth_recovery_denies_operations_and_restart_is_explicit(self):
        # Recovery uses the existing real loopback auth guard, no provider transport.
        with live(self.root) as (origin, token):
            client = Client(origin)
            self.assertEqual(client.call("/settings-recovery")[0], 401)
            client.login(token)
            status, data = client.call("/settings-recovery")
            self.assertEqual(status, 200)
            self.assertEqual(data["status"], "recovery_read_only")
            self.assertFalse(data["authorization"])
            self.assertEqual(data["projected_limits"]["max_drawdown_pct"], "5")
            self.assertNotIn("fixture-private", json.dumps(data))
            self.assertEqual(client.call("/health")[1]["worker_limit"], 0)
            self.assertEqual(client.call("/providers/connect", {})[0], 409)
            self.assertEqual(client.call("/jobs", {})[0], 409)
            for path, body in (("/api/trading/connectors", None),
                               ("/api/trading/watchlist", None),
                               ("/api/trading/settings", b"{}"),
                               ("/api/trading/risk", b"{}"),
                               ("/api/trading/emergency-stop/clear", b"{}"),
                               ("/api/trading/autonomous/start", b"{}")):
                req = Request(origin + path, data=body, headers={
                    "Origin": origin, "X-AQ-Local": "1", "Content-Type": "application/json"})
                with self.assertRaises(HTTPError) as caught:
                    client.opener.open(req, timeout=12)
                self.assertEqual(caught.exception.code, 409)
                self.assertEqual(json.load(caught.exception), {"error": "settings_recovery_required"})
            with self.assertRaisesRegex(ValueError, "^settings_recovery_failed$"):
                self.recovery.recover_settings(self.workspace)
            self.assertEqual(self.original.read_bytes(), CORRUPT)
            self.assertFalse((self.workspace / "jobs.sqlite").exists())
            self.assertFalse((self.workspace / "paper_trading.sqlite3").exists())
            # Simulate an out-of-band edit in a synthetic workspace. It must not
            # change the already-latched recovery process or authorize operations.
            self.original.write_text(json.dumps({"risk": LIMITS}), encoding="utf-8")
            self.assertEqual(client.call("/settings-recovery")[1]["status"], "recovery_read_only")
            self.assertEqual(client.call("/jobs", {})[0], 409)
            self.original.write_bytes(CORRUPT)
        self.recovery.recover_settings(self.workspace)
        self.assertEqual(self.backup.read_bytes(), CORRUPT)
        self.assertFalse(self.marker.exists())
        self.assertEqual(json.loads(self.original.read_text(encoding="utf-8")), {"risk": LIMITS})
        self.assertNotIn("fixture-private", self.original.read_text(encoding="utf-8"))
        with self.assertRaisesRegex(ValueError, "^settings_recovery_failed$"):
            self.recovery.recover_settings(self.workspace)
        with live(self.root) as (origin, token):
            client = Client(origin)
            client.login(token)
            self.assertEqual(client.call("/health")[1]["status"], "ready")
            self.assertEqual(client.call("/settings-recovery")[0], 404)
        self.assertEqual(self.backup.read_bytes(), CORRUPT)
