"""V62-02 / CR-02: real synthetic SQLite latch and mounted route interleavings."""
from asyncio import run, to_thread
from importlib.util import find_spec
import json
import os
from pathlib import Path
import tempfile
from threading import Event
import unittest
from unittest.mock import Mock, patch

from azworxquant.v6.autonomous_runner import AutonomousStrategyRunner
from azworxquant.v6.paper_engine import EngineConfig, PaperTradingEngine


class RunnerStopPersistenceTests(unittest.TestCase):
    def test_latch_survives_reset_and_restart_and_late_quote_is_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "paper.sqlite3"
            engine = PaperTradingEngine(path, EngineConfig(allow_short=False))
            entered, release = Event(), Event()

            def delayed(_):
                entered.set()
                if not release.wait(10):
                    raise TimeoutError("fixture release")
                return {"price": "1.00", "source": "synthetic-fixture"}

            runner = AutonomousStrategyRunner(engine, delayed)
            try:
                runner.start()
                self.assertTrue(entered.wait(10))
                summary = runner.emergency_stop()
                self.assertTrue(summary["emergency_stopped"])
                self.assertEqual(runner.status()["state"], "stopping")
            finally:
                release.set()
                runner.stop()
            self.assertTrue(runner.status()["termination_confirmed"])
            self.assertEqual(engine.get_summary(), summary)
            reopened = PaperTradingEngine(path, EngineConfig(allow_short=False))
            self.assertTrue(reopened.get_summary()["emergency_stopped"])
            self.assertTrue(reopened.reset_account()["emergency_stopped"])
            provider = Mock(side_effect=AssertionError("latched observation"))
            blocked = AutonomousStrategyRunner(reopened, provider).step_once()
            self.assertEqual(blocked["execution"]["status"], "blocked")
            provider.assert_not_called()


class RunnerStopRouteTests(unittest.TestCase):
    def test_clear_reset_and_restart_are_blocked_while_old_worker_is_pending(self):
        if find_spec("fastapi") is None or find_spec("uvicorn") is None:
            if os.environ.get("AQ_REQUIRE_TERMINAL") == "1":
                self.fail("pinned terminal dependencies required")
            self.skipTest("optional terminal dependencies unavailable")
        from fastapi import FastAPI
        from azworxquant.v6 import terminal_trading as tt

        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            entered, release = Event(), Event()

            def delayed(_):
                entered.set()
                if not release.wait(10):
                    raise TimeoutError("fixture release")
                return {"price": "1.00", "source": "synthetic-fixture"}

            app = FastAPI()
            with patch.object(tt.SyntheticMarketAdapter, "fetch_quote", side_effect=delayed):
                tt.mount_trading(app, workspace, session_secrets={})
                endpoints = {r.path: r.endpoint for r in app.routes
                             if r.path.startswith("/api/trading/")}

                async def exercise():
                    start = endpoints["/api/trading/autonomous/start"]
                    status = endpoints["/api/trading/autonomous/status"]
                    clear = endpoints["/api/trading/emergency-stop/clear"]
                    reset = endpoints["/api/trading/reset"]
                    step = endpoints["/api/trading/autonomous/step"]
                    stop = endpoints["/api/trading/autonomous/stop"]
                    estop = endpoints["/api/trading/emergency-stop"]
                    summary = endpoints["/api/trading/summary"]
                    try:
                        self.assertEqual((await start(tt.RunnerStartRequest())).status_code, 200)
                        self.assertTrue(await to_thread(entered.wait, 10))
                        latched = json.loads((await estop()).body)
                        self.assertTrue(latched["emergency_stopped"])
                        pending = json.loads((await status()).body)
                        self.assertEqual(pending["state"], "stopping")
                        self.assertFalse(pending["termination_confirmed"])
                        self.assertEqual((await clear()).status_code, 409)
                        self.assertEqual((await reset(tt.ResetRequest())).status_code, 409)
                        self.assertEqual((await start(tt.RunnerStartRequest())).status_code, 409)
                        self.assertEqual((await step()).status_code, 409)
                    finally:
                        release.set()
                        await stop()
                    self.assertTrue(json.loads((await status()).body)["termination_confirmed"])
                    self.assertEqual(json.loads((await summary()).body), latched)
                    reset_latched = json.loads((await reset(tt.ResetRequest())).body)
                    self.assertTrue(reset_latched["emergency_stopped"])
                    self.assertEqual((await step()).status_code, 409)
                    self.assertFalse(json.loads((await clear()).body)["emergency_stopped"])

                run(exercise())
