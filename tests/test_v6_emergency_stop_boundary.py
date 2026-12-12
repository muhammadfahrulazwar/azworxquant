"""Emergency stop responsiveness under real runner lock contention (synthetic only)."""
import asyncio
from importlib.util import find_spec
import json
import os
from pathlib import Path
import tempfile
from threading import Event, Thread
import unittest
from unittest.mock import patch


class EmergencyStopBoundaryTests(unittest.TestCase):
    def setUp(self):
        if find_spec("fastapi") is None or find_spec("uvicorn") is None:
            if os.environ.get("AQ_REQUIRE_TERMINAL") == "1":
                self.fail("pinned terminal dependencies required")
            self.skipTest("optional terminal dependencies unavailable")
        from fastapi import FastAPI
        from azworxquant.v6 import terminal_trading as tt
        self.tt = tt
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name)
        self.app = FastAPI()
        self.session_secrets = {}
        captured = []
        real = tt.AutonomousStrategyRunner

        def build(*args, **kwargs):
            runner = real(*args, **kwargs)
            captured.append(runner)
            return runner

        with patch.object(tt, "AutonomousStrategyRunner", side_effect=build):
            tt.mount_trading(self.app, self.workspace, session_secrets=self.session_secrets)
        self.runner, = captured
        self.endpoints = {(route.path, method): route.endpoint for route in self.app.routes
                          if route.path.startswith("/api/trading/") for method in route.methods}

    def route(self, path, method="POST"):
        return self.endpoints[("/api/trading/" + path, method)]

    async def seed_local_settings(self):
        response = await self.route("settings")(self.tt.SettingsUpdate(
            ai_combo="fixture-before", ai_api_key="fixture-before"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.session_secrets.get("ai_api_key"))
        self.assertTrue(self.session_secrets.get("gateway"))

    async def assert_local_mutation_boundary(self):
        path = self.workspace / "trading_settings.json"
        before = path.read_bytes()
        memory_before = dict(self.session_secrets)
        with patch.object(self.tt, "_persist_connector_settings",
                          wraps=self.tt._persist_connector_settings) as persist:
            blocked = await self.route("settings")(self.tt.SettingsUpdate(
                ai_combo="fixture-after", ai_api_key="fixture-after"))
            self.assertEqual(blocked.status_code, 409)
            self.assertEqual(json.loads(blocked.body), {"error": "emergency_stop_pending"})
            persist.assert_not_called()
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(self.session_secrets, memory_before)
            revoked = await self.route("credentials/disconnect")()
            self.assertEqual(revoked.status_code, 200)
            self.assertEqual(json.loads(revoked.body), {
                "status": "disconnected", "storage_mode": "session-memory-only"})
            persist.assert_not_called()
        self.assertEqual(path.read_bytes(), before)
        for key in (*self.tt._SECRET_KEYS, "gateway"):
            self.assertNotIn(key, self.session_secrets)
        self.assertEqual((await self.route("emergency-stop/clear")()).status_code, 409)

    def test_waiting_stop_does_not_block_loop_or_allow_competing_clear(self):
        held, release, entered, expired = Event(), Event(), Event(), Event()
        original = self.runner.emergency_stop

        def hold_lock():
            with self.runner._lock:
                held.set()
                if not release.wait(10):
                    expired.set()

        def stop():
            entered.set()
            return original()

        thread = Thread(target=hold_lock)
        thread.start()
        self.assertTrue(held.wait(10))
        prior = self.runner._generation

        async def exercise():
            await self.seed_local_settings()
            task = asyncio.create_task(self.route("emergency-stop")())
            try:
                self.assertTrue(await asyncio.to_thread(entered.wait, 10))
                # No timeout-based speed assertion: release is controlled by this
                # coroutine. Old sync handler can only progress after watchdog.
                self.assertFalse(expired.is_set(), "event loop blocked by emergency stop")
                self.assertFalse(task.done())
                heartbeat = asyncio.Event()
                asyncio.get_running_loop().call_soon(heartbeat.set)
                await heartbeat.wait()
                self.assertFalse(expired.is_set())
                for endpoint in ("emergency-stop/clear", "autonomous/step"):
                    res = await self.route(endpoint)()
                    self.assertEqual(res.status_code, 409)
                    self.assertEqual(json.loads(res.body)["error"], "emergency_stop_pending")
                await self.assert_local_mutation_boundary()
                duplicate = asyncio.create_task(self.route("emergency-stop")())
                await asyncio.sleep(0)
            finally:
                release.set()
            result = await task
            self.assertEqual(result.status_code, 200)
            self.assertEqual(json.loads(result.body), json.loads((await duplicate).body))
            self.assertTrue(json.loads(result.body)["emergency_stopped"])

        try:
            with patch.object(self.runner, "emergency_stop", side_effect=stop) as invoked:
                asyncio.run(exercise())
                invoked.assert_called_once()
            self.assertEqual(self.runner._generation, prior + 1)
            reopened = self.tt.PaperTradingEngine(self.workspace / "paper_trading.sqlite3",
                                                 self.tt.EngineConfig(allow_short=False))
            self.assertTrue(reopened.get_summary()["emergency_stopped"])
        finally:
            release.set()
            thread.join(10)
            self.assertFalse(thread.is_alive())

    def test_cancelled_waiter_does_not_release_pending_gate(self):
        entered, release = Event(), Event()
        original = self.runner.emergency_stop

        def stop():
            entered.set()
            if not release.wait(10):
                raise TimeoutError("fixture release")
            return original()

        async def exercise():
            waiter = asyncio.create_task(self.route("emergency-stop")())
            try:
                self.assertTrue(await asyncio.to_thread(entered.wait, 10))
                waiter.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await waiter
                self.assertEqual((await self.route("emergency-stop/clear")()).status_code, 409)
                joined = asyncio.create_task(self.route("emergency-stop")())
                await asyncio.sleep(0)
            finally:
                release.set()
            self.assertTrue(json.loads((await joined).body)["emergency_stopped"])

        with patch.object(self.runner, "emergency_stop", side_effect=stop) as invoked:
            asyncio.run(exercise())
            invoked.assert_called_once()

    def test_failed_stop_keeps_gate_until_explicit_success(self):
        original = self.runner.emergency_stop

        async def exercise():
            await self.seed_local_settings()
            with patch.object(self.runner, "emergency_stop", side_effect=OSError("private fixture")):
                response = await self.route("emergency-stop")()
            self.assertEqual(response.status_code, 500)
            self.assertEqual(json.loads(response.body), {"error": "emergency_stop_failed"})
            self.assertEqual((await self.route("emergency-stop/clear")()).status_code, 409)
            await self.assert_local_mutation_boundary()
            with patch.object(self.runner, "emergency_stop", side_effect=original) as retry:
                self.assertTrue(json.loads((await self.route("emergency-stop")()).body)["emergency_stopped"])
                retry.assert_called_once()
            recovered = await self.route("settings")(self.tt.SettingsUpdate(ai_combo="fixture-recovered"))
            self.assertEqual(recovered.status_code, 200)
            self.assertTrue(json.loads((await self.route("summary", "GET")()).body)["emergency_stopped"])
        asyncio.run(exercise())
