"""Tighten-only paper Risk_Limits: clamp, startup load, and settings preservation."""

from __future__ import annotations

from asyncio import run
from decimal import Decimal
from importlib.util import find_spec
import json
import os
from pathlib import Path
import tempfile
import unittest


def require_terminal():
    if find_spec("fastapi") is None or find_spec("uvicorn") is None:
        if os.environ.get("AQ_REQUIRE_TERMINAL") == "1":
            raise AssertionError("pinned terminal dependencies required")
        raise unittest.SkipTest("optional terminal dependencies unavailable")


def _endpoint(app, path: str, method: str):
    for route in app.routes:
        if getattr(route, "path", None) == path and method in getattr(route, "methods", set()):
            return route.endpoint
    raise AssertionError(f"route {method} {path} not mounted")


class RiskHelperTests(unittest.TestCase):
    def setUp(self):
        require_terminal()
        from azworxquant.v6 import terminal_trading

        self.tt = terminal_trading

    def test_ceilings_equal_shipped_defaults(self):
        from azworxquant.v6.autonomous_runner import RunnerConfig
        from azworxquant.v6.paper_engine import EngineConfig

        engine, runner = EngineConfig(), RunnerConfig()
        self.assertEqual(self.tt.RISK_CEILINGS, {
            "max_drawdown_pct": engine.max_drawdown_pct,
            "max_position_pct": engine.max_position_pct,
            "max_aggregate_exposure_pct": engine.max_aggregate_exposure_pct,
            "stop_loss_pct": runner.stop_loss_pct,
            "take_profit_pct": runner.take_profit_pct,
        })

    def test_clamp_accepts_tightening_and_merges_current(self):
        current = dict(self.tt.RISK_CEILINGS)
        current["max_position_pct"] = Decimal("20")
        result = self.tt.clamp_risk({"max_drawdown_pct": "10.5", "stop_loss_pct": "0.015"}, current)
        self.assertEqual(result["max_drawdown_pct"], Decimal("10.5"))
        self.assertEqual(result["stop_loss_pct"], Decimal("0.015"))
        self.assertEqual(result["max_position_pct"], Decimal("20"))
        self.assertEqual(result["take_profit_pct"], Decimal("0.03"))
        self.assertEqual(current["max_drawdown_pct"], Decimal("15.0"))  # input not mutated

    def test_clamp_rejects_invalid_values_without_partial_application(self):
        bad_inputs = [
            {"max_drawdown_pct": "15.01"},
            {"max_drawdown_pct": "0"},
            {"max_drawdown_pct": "-1"},
            {"max_drawdown_pct": "NaN"},
            {"max_drawdown_pct": "Infinity"},
            {"max_drawdown_pct": "abc"},
            {"max_drawdown_pct": True},
            {"max_drawdown_pct": None},
            {"max_drawdown_pct": ["10"]},
            {"allow_short": "1"},
            {"max_drawdown_pct": "10", "take_profit_pct": "0.5"},
        ]
        for raw in bad_inputs:
            with self.subTest(raw=raw):
                with self.assertRaisesRegex(ValueError, "risk_limit_out_of_bounds"):
                    self.tt.clamp_risk(raw, dict(self.tt.RISK_CEILINGS))

    def test_load_risk_uses_valid_values_and_ceilings_otherwise(self):
        limits = self.tt.load_risk({
            "max_drawdown_pct": "1",  # legacy top-level field is not authoritative
            "risk": {
                "max_drawdown_pct": "12",
                "max_position_pct": "99",
                "max_aggregate_exposure_pct": True,
                "stop_loss_pct": 0.01,
                "take_profit_pct": "junk",
            },
        })
        self.assertEqual(limits, {
            "max_drawdown_pct": Decimal("12"),
            "max_position_pct": Decimal("25.0"),
            "max_aggregate_exposure_pct": Decimal("100.0"),
            "stop_loss_pct": Decimal("0.01"),
            "take_profit_pct": Decimal("0.03"),
        })
        self.assertEqual(self.tt.load_risk({}), self.tt.RISK_CEILINGS)
        self.assertEqual(self.tt.load_risk({"risk": "not-a-mapping"}), self.tt.RISK_CEILINGS)


class RiskMountTests(unittest.TestCase):
    def setUp(self):
        require_terminal()

    def test_mount_applies_persisted_limits_and_settings_save_preserves_risk(self):
        from fastapi import FastAPI

        from azworxquant.v6.terminal_trading import SettingsUpdate, mount_trading

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            settings_path = ws / "trading_settings.json"
            risk = {"max_drawdown_pct": "10", "max_position_pct": "30",
                    "stop_loss_pct": "0.01", "take_profit_pct": "0.02"}
            settings_path.write_text(json.dumps({"risk": risk}), encoding="utf-8")

            app = FastAPI()
            mount_trading(app, ws, session_secrets={})

            save = _endpoint(app, "/api/trading/settings", "POST")
            response = run(save(SettingsUpdate(mt5_login="12345", mt5_server="Demo-Server")))
            self.assertEqual(response.status_code, 200)
            on_disk = json.loads(settings_path.read_text(encoding="utf-8"))
            self.assertEqual(on_disk["risk"], risk)
            self.assertEqual(on_disk["mt5_login"], "12345")

    def test_settings_write_failure_preserves_disk_and_session_secrets(self):
        from unittest.mock import patch

        from fastapi import FastAPI

        from azworxquant.v6 import settings_storage, terminal_trading

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            path = ws / "trading_settings.json"
            old = '{"risk":{"max_drawdown_pct":"10"},"mt5_login":"fixture"}'
            path.write_text(old, encoding="utf-8")
            secrets = {"ai_api_key": "fixture-old", "gateway": "fixture-old"}
            app = FastAPI()
            terminal_trading.mount_trading(app, ws, session_secrets=secrets)
            save = _endpoint(app, "/api/trading/settings", "POST")
            with patch.object(settings_storage.os, "replace", side_effect=OSError("fixture failure")):
                response = run(save(terminal_trading.SettingsUpdate(ai_api_key="fixture-new")))
            self.assertEqual(response.status_code, 500)
            self.assertEqual(json.loads(response.body)["error"], "settings_persist_failed")
            self.assertEqual(path.read_text(encoding="utf-8"), old)
            self.assertEqual(secrets, {"ai_api_key": "fixture-old", "gateway": "fixture-old"})
            self.assertEqual(list(ws.glob(".trading_settings.*.tmp")), [])

            path.write_text("{broken", encoding="utf-8")
            response = run(save(terminal_trading.SettingsUpdate(ai_api_key="fixture-new")))
            self.assertEqual(response.status_code, 500)
            self.assertEqual(path.read_text(encoding="utf-8"), "{broken")
            self.assertEqual(secrets, {"ai_api_key": "fixture-old", "gateway": "fixture-old"})

    def test_mount_builds_configs_from_load_risk(self):
        from fastapi import FastAPI

        from azworxquant.v6 import terminal_trading

        captured = {}
        real_engine, real_runner = terminal_trading.PaperTradingEngine, terminal_trading.AutonomousStrategyRunner

        class RecordingEngine(real_engine):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                captured["engine"] = self.config

        class RecordingRunner(real_runner):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                captured["runner"] = kwargs["config"]

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "trading_settings.json").write_text(json.dumps({"risk": {
                "max_drawdown_pct": "10", "max_position_pct": "30",
                "max_aggregate_exposure_pct": "50", "stop_loss_pct": "0.01",
                "take_profit_pct": "0.02"}}), encoding="utf-8")
            terminal_trading.PaperTradingEngine = RecordingEngine
            terminal_trading.AutonomousStrategyRunner = RecordingRunner
            try:
                terminal_trading.mount_trading(FastAPI(), ws, session_secrets={})
            finally:
                terminal_trading.PaperTradingEngine = real_engine
                terminal_trading.AutonomousStrategyRunner = real_runner

        engine, runner = captured["engine"], captured["runner"]
        self.assertFalse(engine.allow_short)
        self.assertEqual(engine.max_drawdown_pct, Decimal("10"))
        self.assertEqual(engine.max_position_pct, Decimal("25.0"))  # above ceiling -> ceiling
        self.assertEqual(engine.max_aggregate_exposure_pct, Decimal("50"))
        self.assertEqual(runner.stop_loss_pct, Decimal("0.01"))
        self.assertEqual(runner.take_profit_pct, Decimal("0.02"))


CEILINGS = {"max_drawdown_pct": "15.0", "max_position_pct": "25.0",
            "max_aggregate_exposure_pct": "100.0", "stop_loss_pct": "0.015", "take_profit_pct": "0.03"}
TIGHTER = {"max_drawdown_pct": "10", "max_position_pct": "20",
           "stop_loss_pct": "0.01", "take_profit_pct": "0.02"}


def _trading(client, path, body=None):
    import urllib.error
    import urllib.request

    data = None if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode())
    headers = {} if data is None else {"Origin": client.origin, "X-AQ-Local": "1",
                                       "Content-Type": "application/json"}
    request = urllib.request.Request(client.origin + path, data=data, headers=headers,
                                     method="GET" if data is None else "POST")
    try:
        with client.opener.open(request, timeout=12) as response:
            return response.code, json.load(response)
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc)


class RiskEndpointTests(unittest.TestCase):
    def setUp(self):
        require_terminal()

    def test_risk_endpoints_tighten_only_persist_and_enforce(self):
        from tests.test_v6_mission18 import Client, live

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with live(root) as (origin, token):
                client = Client(origin)
                client.login(token)
                status, payload = _trading(client, "/api/trading/risk")
                self.assertEqual(status, 200)
                self.assertEqual(payload, {"limits": CEILINGS, "ceilings": CEILINGS, "fee_bps": "5",
                                           "slippage_bps": "2", "allow_short": False,
                                           "editable": "tighten-only"})

                status, payload = _trading(client, "/api/trading/risk", TIGHTER)
                self.assertEqual(status, 200)
                expected = {**CEILINGS, **TIGHTER}
                self.assertEqual(payload["limits"], expected)
                self.assertEqual(_trading(client, "/api/trading/risk")[1]["limits"], expected)

                rejected = [
                    {"max_drawdown_pct": "15.01"}, {"max_position_pct": "0"},
                    {"stop_loss_pct": "-0.01"}, {"take_profit_pct": "NaN"},
                    {"max_drawdown_pct": "Infinity"}, {"allow_short": "true"},
                    {"max_drawdown_pct": True}, {"max_drawdown_pct": 5.0},
                    {"max_drawdown_pct": "5", "max_position_pct": "26"},
                    {}, ["max_drawdown_pct"], b"not json",
                ]
                for body in rejected:
                    with self.subTest(body=body):
                        status, error = _trading(client, "/api/trading/risk", body)
                        self.assertEqual((status, error), (400, {"error": "risk_limit_out_of_bounds"}))
                        current = _trading(client, "/api/trading/risk")[1]
                        self.assertEqual(current["limits"], expected)
                        self.assertIs(current["allow_short"], False)

                # Connector settings saves must not erase the persisted Risk_Limits.
                status, _ = _trading(client, "/api/trading/settings", {"mt5_login": "12345"})
                self.assertEqual(status, 200)
                on_disk = json.loads((root / "jobs" / "trading_settings.json").read_text(encoding="utf-8"))
                self.assertEqual(on_disk["risk"], expected)
                self.assertEqual(on_disk["mt5_login"], "12345")

                # The tightened max_position_pct is enforced by the mounted engine.
                self.assertEqual(_trading(client, "/api/trading/risk", {"max_position_pct": "1"})[0], 200)
                status, mode = _trading(client, "/api/trading/mode", {"mode": "autonomous"})
                self.assertEqual((status, mode["operating_mode"]), (200, "autonomous"))
                status, signal = _trading(client, "/api/trading/signal", {
                    "symbol": "XAU/USD", "decision": "BUY", "price": "2650", "qty": "0.5"})
                self.assertEqual(status, 200)
                self.assertEqual(signal["result"]["status"], "rejected")
                self.assertEqual(signal["result"]["reason"],
                                 "Position size exceeds max_position_pct risk limit")

            with live(root) as (origin, token):
                client = Client(origin)
                client.login(token)
                status, payload = _trading(client, "/api/trading/risk")
                self.assertEqual(status, 200)
                self.assertEqual(payload["limits"], {**CEILINGS, **TIGHTER, "max_position_pct": "1"})

    def test_persist_failure_leaves_limits_unchanged(self):
        from fastapi import FastAPI

        from azworxquant.v6.terminal_trading import mount_trading

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            settings_path = ws / "trading_settings.json"
            app = FastAPI()
            mount_trading(app, ws, session_secrets={})
            settings_path.write_text("{corrupt", encoding="utf-8")

            class FakeRequest:
                async def body(self):
                    return json.dumps({"max_drawdown_pct": "5"}).encode()

            response = run(_endpoint(app, "/api/trading/risk", "POST")(FakeRequest()))
            self.assertEqual(response.status_code, 500)
            self.assertEqual(json.loads(response.body), {"error": "risk_persist_failed"})
            self.assertEqual(settings_path.read_text(encoding="utf-8"), "{corrupt")
            current = json.loads(run(_endpoint(app, "/api/trading/risk", "GET")()).body)
            self.assertEqual(current["limits"], CEILINGS)


if __name__ == "__main__":
    unittest.main()
