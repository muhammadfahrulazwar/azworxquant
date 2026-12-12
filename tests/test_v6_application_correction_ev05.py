"""Focused EV-05 regression using the real offline runner and paper engine."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import unittest

from azworxquant.v6.autonomous_runner import AutonomousStrategyRunner
from azworxquant.v6.paper_engine import PaperTradingEngine


class TickBudgetLifecycleTests(unittest.TestCase):
    def test_exhausted_background_start_is_blocked_without_reset(self):
        with TemporaryDirectory() as tmp:
            engine = PaperTradingEngine(Path(tmp) / "paper.sqlite3")
            calls = []

            def quote(symbol):
                calls.append(symbol)
                return {"price": "2650.00", "source": "synthetic-fixture",
                        "timestamp_utc": "2026-01-15T00:00:00+00:00"}

            runner = AutonomousStrategyRunner(engine, quote)
            self.assertEqual(runner.config.max_ticks, 1000)
            # Deterministic boundary fixture: the last tick uses the real worker.
            with runner._lock:
                runner._ticks_processed = 999
            try:
                self.assertEqual(runner.start()["state"], "running")
                deadline = monotonic() + 8
                while monotonic() < deadline:
                    status = runner.status()
                    if status["state"] == "stopped" and status["termination_confirmed"]:
                        break
                    sleep(0.02)
                self.assertEqual(status["state"], "stopped")
                self.assertTrue(status["termination_confirmed"])
                self.assertEqual(status["ticks_processed"], 1000)
                self.assertTrue(status["tick_budget_exhausted"])
                self.assertEqual(calls, ["XAU/USD"])
                # Blocked starts must not create workers or change operating mode.
                engine.set_operating_mode("manual")
                for _ in range(3):
                    blocked = runner.start()
                    self.assertEqual(blocked["state"], "stopped")
                    self.assertEqual(blocked["ticks_processed"], 1000)
                    self.assertTrue(blocked["termination_confirmed"])
                    self.assertTrue(blocked["tick_budget_exhausted"])
                self.assertEqual(calls, ["XAU/USD"])
                self.assertEqual(engine.get_summary()["operating_mode"], "manual")
                # Keep the independently authorized manual step contract unchanged.
                runner.step_once()
                self.assertEqual(runner.status()["ticks_processed"], 1001)
                self.assertEqual(len(calls), 2)
                self.assertTrue(runner.start()["tick_budget_exhausted"])
                self.assertEqual(len(calls), 2)
            finally:
                runner.stop()
            # New runner instance checks process-local initialization only; a real
            # terminal process restart remains a separate application test.
            fresh = AutonomousStrategyRunner(engine, quote)
            self.assertEqual(fresh.status()["ticks_processed"], 0)
            self.assertFalse(fresh.status()["tick_budget_exhausted"])


if __name__ == "__main__":
    unittest.main()
