"""D07 compatibility projection is separate from operational trust."""
from decimal import Decimal
from importlib.util import find_spec
import os
from pathlib import Path
import tempfile
import unittest


class SettingsProjectionTests(unittest.TestCase):
    def setUp(self):
        if find_spec("fastapi") is None or find_spec("uvicorn") is None:
            if os.environ.get("AQ_REQUIRE_TERMINAL") == "1":
                self.fail("pinned terminal dependencies required")
            self.skipTest("optional terminal dependencies unavailable")
        from azworxquant.v6 import terminal_trading as tt
        self.tt = tt
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "settings.json"

    def test_original_counterexamples_and_mixed_siblings(self):
        for raw, drawdown in ((b"\x80", "15.0"), (b"0", "15.0"), (b"", "15.0"),
                              (b'{"risk":{"max_drawdown_pct":"5","max_position_pct":NaN}}', "5"),
                              (b'{"risk":{"max_drawdown_pct":"5","max_drawdown_pct":"6"}}', "15.0")):
            with self.subTest(raw=raw):
                self.path.write_bytes(raw)
                projected = self.tt._load_settings(self.path)
                self.assertEqual(set(projected), {"risk"})
                limits = self.tt.load_risk(projected)
                self.assertEqual(limits["max_drawdown_pct"], Decimal(drawdown))
                self.assertEqual(limits["max_position_pct"], Decimal("25.0"))
                with self.assertRaisesRegex(ValueError, "^settings_read_failed$"):
                    self.tt._load_operational_settings(self.path)
                self.assertEqual(self.path.read_bytes(), raw)

    def test_untrusted_endpoint_never_migrates_secrets_or_authorizes(self):
        raw = b'{"risk":{"max_drawdown_pct":"5"},"ai_base_url":"http://localhost/v1?fixture=private-fixture","ai_api_key":"fixture-secret"}'
        self.path.write_bytes(raw)
        self.assertEqual(self.tt._load_settings(self.path), {"risk": {
            "max_drawdown_pct": "5", "max_position_pct": "25.0",
            "max_aggregate_exposure_pct": "100.0", "stop_loss_pct": "0.015",
            "take_profit_pct": "0.03"}})
        with self.assertRaisesRegex(ValueError, "^invalid persisted settings endpoint$"):
            self.tt._load_operational_settings(self.path)
        with self.assertRaisesRegex(self.tt.SettingsReadError, "^settings_read_failed$"):
            self.tt._strip_legacy_plaintext_secrets(self.path)
        self.assertEqual(self.path.read_bytes(), raw)

    def test_valid_documents_keep_per_field_clamping(self):
        raw = b'{"risk":{"max_drawdown_pct":"5","max_position_pct":"999","stop_loss_pct":true}}'
        self.path.write_bytes(raw)
        expected = self.tt.load_risk(self.tt._load_settings(self.path))
        self.assertEqual(expected, self.tt.load_risk(self.tt._load_operational_settings(self.path)))
        self.assertEqual(expected["max_drawdown_pct"], Decimal("5"))
        self.assertEqual(expected["max_position_pct"], Decimal("25.0"))
        self.assertEqual(self.path.read_bytes(), raw)

    def test_missing_file_is_not_corruption(self):
        self.assertEqual(self.tt.load_risk(self.tt._load_settings(self.path)), self.tt.RISK_CEILINGS)
        self.assertEqual(self.tt.load_risk(self.tt._load_operational_settings(self.path)), self.tt.RISK_CEILINGS)
        self.assertFalse(self.path.exists())
