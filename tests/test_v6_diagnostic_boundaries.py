"""C08: diagnostic-only metadata, no strategy or accounting changes."""
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from azworxquant.v6.paper_engine import PaperTradingEngine, EngineConfig
from azworxquant.v6.autonomous_runner import AutonomousStrategyRunner

if __package__:
    from .test_v6_mission18 import Client, live
else:
    from test_v6_mission18 import Client, live


class ReportingBoundaryTests(unittest.TestCase):
    def test_population_metadata_explains_bounded_view_without_changing_legacy_values(self):
        with TemporaryDirectory() as tmp:
            engine = PaperTradingEngine(Path(tmp) / "fixture.sqlite", EngineConfig())
            empty = engine.get_summary()
            self.assertEqual(empty["reporting_scope"]["closed_positions_total"], 0)
            self.assertFalse(empty["reporting_scope"]["profit_factor_defined"])
            self.assertFalse(empty["reporting_scope"]["win_rate_defined"])
            # Direct synthetic records, not orders, execution or a strategy run.
            with engine._connect() as db:
                for i in range(51):
                    stamp = f"2025-01-01T00:{i:02d}:00+00:00"
                    db.execute(
                        "INSERT INTO positions (position_id,symbol,side,qty,entry_price,current_price,"
                        "strategy,status,realized_pnl,opened_utc,closed_utc) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (str(i), "XAU/USD", "BUY", "1", "1", "1", "fixture", "CLOSED",
                         "-1" if i == 0 else "1", stamp, stamp))
            result = engine.get_summary()
            self.assertEqual(len(result["closed_positions"]), 50)
            self.assertEqual(result["realized_pnl"], "49.00")
            self.assertEqual(result["profit_factor"], 99.9)
            self.assertEqual(result["reporting_scope"], {
                "closed_positions_total": 51, "closed_positions_returned": 50,
                "closed_positions_truncated": True,
                "legacy_rate_and_factor_scope": "returned_closed_positions",
                "realized_pnl_scope": "all_positions",
                "win_rate_defined": True, "profit_factor_defined": False,
            })

    def test_runner_error_categories_are_fixed_and_do_not_echo_messages(self):
        engine = Mock()
        engine.get_summary.return_value = {"emergency_stopped": False}
        for exc, category in (
            (sqlite3.OperationalError("fixture-private"), "storage_error"),
            (ValueError("fixture-private"), "invalid_value"),
            (TimeoutError("fixture-private"), "timeout"),
            (RuntimeError("fixture-private"), "operation_error"),
        ):
            with self.subTest(category=category):
                runner = AutonomousStrategyRunner(engine, Mock())
                with patch.object(runner, "step_once", side_effect=exc):
                    runner._run_loop(0)
                status = runner.status()
                self.assertEqual(status["last_error"], "market_or_execution_error")
                self.assertEqual(status["last_error_category"], category)
                self.assertNotIn("fixture-private", json.dumps(status))
        engine.submit_signal.assert_not_called()


class HealthBoundaryTests(unittest.TestCase):
    def test_health_separates_ready_from_authorization(self):
        with TemporaryDirectory() as tmp, live(Path(tmp)) as (origin, token):
            client = Client(origin)
            self.assertEqual(client.call("/health")[0], 401)
            client.login(token)
            code, data = client.call("/health")
            self.assertEqual(code, 200)
            self.assertEqual(data["status"], "ready")
            self.assertEqual(data["settings_state"], "validated_at_startup")
            self.assertFalse(data["external_authorized"])
            self.assertFalse(data["broker_configured"])
            self.assertFalse(data["external_inference"])
            self.assertEqual(client.call("/security")[1]["data"]["provider_inference"], "offline-only")
