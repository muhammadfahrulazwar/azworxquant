"""Comprehensive security, AI integration, autonomous runner, and risk/accounting tests for V6."""

from __future__ import annotations

from asyncio import run
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import socket
import threading
import time

try:
    from fastapi import FastAPI
    import uvicorn
    from azworxquant.v6.terminal_trading import mount_trading
except ModuleNotFoundError:
    FastAPI = None
    uvicorn = None
    mount_trading = None

try:
    from azworxquant.v6.trading_ai import request_ai_trading_decision
except ModuleNotFoundError:
    request_ai_trading_decision = None

from azworxquant.v6.autonomous_runner import AutonomousStrategyRunner, RunnerConfig
from azworxquant.v6.paper_engine import EngineConfig, PaperTradingEngine
from azworxquant.v6.terminal_broker import TerminalBroker, accounting_history, build_gateway_config


@unittest.skipIf(
    FastAPI is None or uvicorn is None or mount_trading is None,
    "optional terminal dependencies not installed",
)
class CredentialSecurityTests(unittest.TestCase):
    def test_secrets_never_persisted_and_legacy_plaintext_stripped(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            settings_path = ws / "trading_settings.json"
            # Simulate legacy plaintext file
            settings_path.write_text(
                json.dumps({
                    "ai_base_url": "http://localhost:20128/v1",
                    "ai_api_key": "sk-legacy-secret-123",
                    "mt5_password": "mt5-legacy-password",
                    "ccxt_api_key": "ccxt-legacy-key",
                    "ccxt_api_secret": "ccxt-legacy-secret",
                }),
                encoding="utf-8",
            )

            app = FastAPI()
            session_secrets: dict[str, str] = {}
            mount_trading(app, ws, session_secrets=session_secrets)

            sock = socket.socket()
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
            sock.close()

            server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
            t = threading.Thread(target=server.run, daemon=True)
            t.start()
            base = f"http://127.0.0.1:{port}"
            for _ in range(30):
                try:
                    with urlopen(f"{base}/api/trading/settings", timeout=1) as r:
                        if r.status == 200:
                            break
                except Exception:
                    time.sleep(0.1)

            try:
                # On load, legacy plaintext secrets must be stripped from disk
                disk_after_mount = settings_path.read_text(encoding="utf-8")
                for leaked in ("sk-legacy-secret-123", "mt5-legacy-password", "ccxt-legacy-key", "ccxt-legacy-secret"):
                    self.assertNotIn(leaked, disk_after_mount)

                # Save new secrets via API
                req = Request(
                    f"{base}/api/trading/settings",
                    data=json.dumps({
                        "ai_base_url": "http://localhost:20128/v1",
                        "ai_api_key": "sk-session-only-999",
                        "mt5_password": "mt5-session-pass",
                        "ccxt_api_key": "ccxt-session-key",
                        "ccxt_api_secret": "ccxt-session-secret",
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen(req, timeout=2) as resp:
                    self.assertEqual(resp.status, 200)
                    raw_text = resp.read().decode("utf-8")
                    body = json.loads(raw_text)
                self.assertEqual(body["ai_api_key"], "***")
                self.assertTrue(body["has_ai_api_key"])
                self.assertEqual(body["storage_mode"], "session-memory-only")

                # Verify disk and sqlite contain zero secrets
                disk_after_save = settings_path.read_text(encoding="utf-8")
                db_bytes = (ws / "paper_trading.sqlite3").read_bytes()
                for secret in ("sk-session-only-999", "mt5-session-pass", "ccxt-session-key", "ccxt-session-secret"):
                    self.assertNotIn(secret, disk_after_save)
                    self.assertNotIn(secret.encode("utf-8"), db_bytes)
                    self.assertNotIn(secret, raw_text)

                # GET settings must also mask secrets
                with urlopen(f"{base}/api/trading/settings", timeout=2) as get_resp:
                    get_text = get_resp.read().decode("utf-8")
                    self.assertEqual(json.loads(get_text)["ai_api_key"], "***")
                    self.assertNotIn("sk-session-only-999", get_text)

                # Disconnect clears session secrets
                disc_req = Request(f"{base}/api/trading/credentials/disconnect", data=b"{}", headers={"Content-Type": "application/json"}, method="POST")
                with urlopen(disc_req, timeout=2) as disc:
                    self.assertEqual(disc.status, 200)
                self.assertEqual(session_secrets, {})
                with urlopen(f"{base}/api/trading/settings", timeout=2) as get_after_resp:
                    get_after = json.loads(get_after_resp.read().decode("utf-8"))
                self.assertFalse(get_after["has_ai_api_key"])
                self.assertTrue(get_after["restart_credentials_required"])

                # Invalid URL rejected
                bad_req = Request(
                    f"{base}/api/trading/settings",
                    data=json.dumps({"ai_base_url": "file:///etc/passwd"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with self.assertRaises(HTTPError) as ctx:
                    urlopen(bad_req, timeout=2)
                self.assertEqual(ctx.exception.code, 400)
            finally:
                server.should_exit = True
                t.join(timeout=2)

    def test_invalid_url_rejected(self):
        pass


class PaperEngineRiskAndAccountingTests(unittest.TestCase):
    def test_risk_limits_enforced_without_4x_multiplier(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = PaperTradingEngine(
                Path(tmp) / "paper.sqlite3",
                EngineConfig(starting_balance=Decimal("10000.00"), max_position_pct=Decimal("25.0")),
            )
            engine.set_operating_mode("autonomous")

            # $2650 > 25% of $10000 ($2500) -> MUST be rejected
            res_over = engine.submit_signal(
                symbol="XAU/USD",
                decision="BUY",
                price=Decimal("2650.00"),
                qty=Decimal("1.0"),
                client_order_id="over-limit-1",
            )
            self.assertEqual(res_over["status"], "rejected")

            # Negative / zero price or qty -> MUST be rejected
            res_neg = engine.submit_signal(
                symbol="XAU/USD",
                decision="BUY",
                price=Decimal("-10"),
                qty=Decimal("0.5"),
                client_order_id="neg-price-1",
            )
            self.assertEqual(res_neg["status"], "rejected")

    def test_partial_close_and_protective_exits_and_emergency_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = PaperTradingEngine(
                Path(tmp) / "paper.sqlite3",
                EngineConfig(starting_balance=Decimal("10000.00"), max_position_pct=Decimal("25.0")),
            )
            engine.set_operating_mode("autonomous")

            # Open 0.5 XAU/USD at 2000.00 with SL=1950, TP=2100
            res_open = engine.submit_signal(
                symbol="XAU/USD",
                decision="BUY",
                price=Decimal("2000.00"),
                qty=Decimal("0.5"),
                stop_loss=Decimal("1950.00"),
                take_profit=Decimal("2100.00"),
                client_order_id="open-1",
            )
            self.assertEqual(res_open["status"], "filled")

            # Partial close 0.2
            res_part = engine.submit_signal(
                symbol="XAU/USD",
                decision="SELL",
                price=Decimal("2020.00"),
                qty=Decimal("0.2"),
                client_order_id="part-1",
            )
            self.assertEqual(res_part["status"], "filled")
            summary = engine.get_summary()
            self.assertEqual(len(summary["open_positions"]), 1)
            self.assertEqual(Decimal(summary["open_positions"][0]["qty"]), Decimal("0.3"))
            self.assertGreater(Decimal(summary["open_positions"][0]["unrealized_pnl"]), Decimal("0"))

            # Trigger take_profit at 2105.00
            exits = engine.check_protective_exits("XAU/USD", Decimal("2105.00"))
            self.assertEqual(len(exits), 1)
            self.assertEqual(exits[0]["result"]["status"], "filled")
            self.assertEqual(len(engine.get_summary()["open_positions"]), 0)

            # Emergency stop blocks new orders until cleared
            engine.emergency_stop()
            blocked = engine.submit_signal(
                symbol="XAU/USD",
                decision="BUY",
                price=Decimal("2000.00"),
                qty=Decimal("0.1"),
                client_order_id="blocked-1",
            )
            self.assertEqual(blocked["status"], "blocked")
            engine.clear_emergency_stop()
            engine.set_operating_mode("autonomous")
            res_after = engine.submit_signal(
                symbol="XAU/USD",
                decision="BUY",
                price=Decimal("2000.00"),
                qty=Decimal("0.1"),
                stop_loss=Decimal("1950.00"),
                client_order_id="after-clear-1",
            )
            self.assertEqual(res_after["status"], "filled")
            exits = engine.check_protective_exits("XAU/USD", Decimal("1945.00"))
            self.assertEqual(len(exits), 1)
            self.assertIn("Stop loss", exits[0]["reason"])
            self.assertEqual(exits[0]["result"]["status"], "filled")
            self.assertEqual(engine.get_summary()["open_positions"], [])

            engine.submit_signal(
                symbol="XAU/USD", decision="BUY", price=Decimal("2000.00"), qty=Decimal("0.1"),
                client_order_id="before-second-stop",
            )
            engine.emergency_stop({"XAU/USD": Decimal("1945.00")})
            stopped = engine.get_summary()
            self.assertEqual(stopped["open_positions"], [])
            self.assertEqual(stopped["equity"], stopped["cash_balance"])


class AIGatewayAndRunnerTests(unittest.TestCase):
    @unittest.skipIf(request_ai_trading_decision is None, "optional pydantic/trading_ai dependencies not installed")
    def test_real_terminal_broker_contract_and_durable_accounting(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            # Fail-closed when broker is None
            res_none = request_ai_trading_decision(
                broker=None,
                work_dir=ws / "trading_ai_work",
                symbol="XAU/USD",
                price="2650.00",
                market_summary={"trend": "up"},
            )
            self.assertEqual(res_none["status"], "unavailable")
            self.assertEqual(res_none["error"], "broker_not_configured")

            # Construct REAL TerminalBroker using build_gateway_config
            cfg = build_gateway_config(
                "http://127.0.0.1:20128/v1",
                "azworxquant",
                tier="free",
                total_token_budget=4096,
                max_output_tokens=512,
                provider_id="gateway",
            )
            cfg_path = ws / "gateway_config.json"
            cfg_path.write_text(json.dumps(cfg), encoding="utf-8")

            def raw_gateway_transport(profile, path, secret, body):
                # Must receive provider-bound secret, valid JSON body, and return raw UTF-8 bytes
                assert secret == "sk-real-broker-test-secret"
                assert path == "/chat/completions"
                req_json = json.loads(body)
                assert req_json["model"] == "azworxquant"
                return json.dumps({
                    "model": "azworxquant",
                    "usage": {"prompt_tokens": 42, "completion_tokens": 28, "total_tokens": 70},
                    "choices": [{
                        "message": {
                            "content": "Analysis complete.\n```json\n{\"decision\":\"BUY\",\"confidence\":0.88,\"strategy\":\"S2\",\"reason\":\"Momentum breakout\"}\n```"
                        }
                    }],
                }).encode("utf-8")

            broker = TerminalBroker(
                cfg_path,
                {"gateway": "sk-real-broker-test-secret"},
                paid_authorized=False,
                transport=raw_gateway_transport,
            )
            work_dir = ws / "trading_ai_work"
            res = request_ai_trading_decision(
                broker=broker,
                work_dir=work_dir,
                symbol="XAU/USD",
                price="2650.00",
                market_summary={"trend": "up", "source": "synthetic-deterministic-fixture"},
                cycle=1,
            )
            self.assertEqual(res["status"], "ok")
            self.assertEqual(res["proposal"]["decision"], "BUY")
            self.assertEqual(res["model"], "azworxquant")
            self.assertEqual(res["accounting"]["usage_state"], "reconciled")
            self.assertEqual(res["accounting"]["reported_tokens"], 70)

            # Verify durable SQLite accounting in jobs.sqlite
            rows = accounting_history(ws / "jobs.sqlite", "trading_ai_work")
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["provider"], "gateway")
            self.assertEqual(rows[0]["requested_model"], "azworxquant")
            self.assertEqual(rows[0]["returned_model"], "azworxquant")

    @unittest.skipIf(mount_trading is None, "optional terminal dependencies not installed")
    def test_bounded_ai_step_routes_proposals_to_paper_and_persists_results(self):
        from azworxquant.v6.terminal_trading import RunnerStartRequest

        for decision, qty, funding, expected in (
            ("BUY", "0.5", "flat", "filled"), ("BUY", "2", "flat", "rejected"),
            ("BUY", "0.5", "stopped_during_inference", "blocked"),
            ("SELL", "0.5", "flat", "rejected"), ("SELL", "0.5", "long", "filled"),
            ("HOLD", "0.5", "flat", "hold"),
            ("HOLD", "0.5", "at_background_cap", "hold"),
        ):
            with self.subTest(decision=decision, qty=qty, funding=funding), tempfile.TemporaryDirectory() as tmp:
                ws = Path(tmp)
                cfg = ws / "gateway_config.json"
                cfg.write_text(json.dumps(build_gateway_config(
                    "http://127.0.0.1:20128/v1", "free-model", tier="free",
                    total_token_budget=4096, max_output_tokens=512,
                )), encoding="utf-8")
                sent = []

                def transport(profile, path, secret, body):
                    sent.append((secret, json.loads(body)))
                    if funding == "stopped_during_inference":
                        engine.emergency_stop()
                    proposal = {"decision": decision, "confidence": 0.8, "strategy": "S2", "reason": "Fixture"}
                    return json.dumps({
                        "model": "free-model",
                        "usage": {"prompt_tokens": 42, "completion_tokens": 28, "total_tokens": 70},
                        "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(proposal)}}],
                    }).encode()

                app = FastAPI()
                app.state.external_authorized = True
                app.state.jobs = SimpleNamespace(external_broker=TerminalBroker(cfg, {}, transport=transport))
                def make_runner(*args, **kwargs):
                    runner = AutonomousStrategyRunner(*args, **kwargs)
                    if funding == "at_background_cap":
                        self.assertEqual(runner.config.max_ticks, 1000)
                        runner._ticks_processed = runner.config.max_ticks
                    return runner

                with patch("azworxquant.v6.terminal_trading.AutonomousStrategyRunner", new=make_runner):
                    mount_trading(app, ws)
                engine = PaperTradingEngine(ws / "paper_trading.sqlite3")
                if funding == "long":
                    engine.set_operating_mode("autonomous")
                    seed = engine.submit_signal(
                        symbol="XAU/USD", decision="BUY", price=Decimal("2645.00"), qty=Decimal("0.5")
                    )
                    self.assertEqual(seed["status"], "filled")
                    engine.set_operating_mode("manual")
                endpoints = {r.path: r.endpoint for r in app.routes if hasattr(r, "endpoint")}

                async def exercise():
                    status = json.loads((await endpoints["/api/trading/ai-status"]()).body)
                    self.assertTrue(status["connected"])
                    self.assertNotIn("fixture-only-secret", json.dumps(status))
                    start = endpoints["/api/trading/autonomous/start"]
                    if funding == "at_background_cap":
                        before = engine.get_summary()
                        blocked = await start(RunnerStartRequest())
                        self.assertEqual(blocked.status_code, 409)
                        self.assertEqual(json.loads(blocked.body), {"error": "runner_tick_budget_exhausted"})
                        self.assertEqual(engine.get_summary(), before)
                        self.assertEqual(sent, [])
                    payload = {"decision_mode": "ai", "qty": qty}
                    self.assertEqual((await start(RunnerStartRequest(**payload, feed_source="ccxt"))).status_code, 400)
                    reply = await start(RunnerStartRequest(**payload))
                    self.assertEqual(reply.status_code, 200)
                    result = json.loads(reply.body)
                    if funding == "at_background_cap":
                        self.assertEqual(result["runner"]["ticks_processed"], 1001)
                        self.assertTrue(result["runner"]["tick_budget_exhausted"])
                        self.assertEqual(result["runner"]["state"], "stopped")
                        self.assertEqual(engine.get_summary()["operating_mode"], before["operating_mode"])
                    step = result["step"]
                    self.assertEqual(step["decision"], decision)
                    self.assertEqual(step["decision_source"], "external-mock")
                    self.assertEqual(step["execution"]["status"], expected)
                    persisted = PaperTradingEngine(ws / "paper_trading.sqlite3").latest_ai_step()
                    self.assertEqual(persisted, step)
                    if funding == "stopped_during_inference":
                        self.assertTrue(engine.get_summary()["emergency_stopped"])
                        self.assertEqual(engine.get_summary()["orders"], [])
                        await endpoints["/api/trading/emergency-stop/clear"]()
                    if funding == "long":
                        self.assertEqual(engine.get_summary()["open_positions"], [])
                    second = await start(RunnerStartRequest(**payload))
                    self.assertEqual(second.status_code, 409)
                    self.assertEqual(json.loads(second.body)["error"], "request_budget_exhausted")
                    self.assertEqual(PaperTradingEngine(ws / "paper_trading.sqlite3").latest_ai_step(), step)
                    await endpoints["/api/trading/emergency-stop"]()
                    self.assertEqual((await start(RunnerStartRequest(**payload))).status_code, 409)

                with patch.dict("os.environ", {"AQ_GATEWAY_API_KEY": "fixture-only-secret"}):
                    run(exercise())
                self.assertEqual(len(sent), 1)
                self.assertEqual(sent[0][0], "fixture-only-secret")

    def test_autonomous_runner_step_and_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = PaperTradingEngine(Path(tmp) / "paper.sqlite3", EngineConfig())
            prices = iter(["2650.00", "2652.00", "2655.00", "2660.00"])
            runner = AutonomousStrategyRunner(
                engine,
                lambda sym: {"symbol": sym, "price": next(prices, "2660.00"), "source": "synthetic-test"},
                config=RunnerConfig(symbol="XAU/USD", qty=Decimal("0.5"), interval_seconds=0.5),
            )
            engine.set_operating_mode("autonomous")
            for _ in range(4):
                rec = runner.step_once()
            st = runner.status()
            self.assertEqual(st["ticks_processed"], 4)
            self.assertEqual(rec["decision"], "BUY")
            self.assertEqual(rec["execution"]["status"], "filled")
