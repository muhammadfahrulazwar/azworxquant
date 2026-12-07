"""Tests for V6.1 Mission 10 — Universal AI Provider, Runtime Isolation & Multi-Market Foundation."""

from contextlib import closing
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from azworxquant.market_data.core import checksum
import azworxquant.v6.dashboard as dash
from azworxquant.v6.ai_provider import (
    AIProviderConfig,
    UniversalAIProvider,
    load_ai_config,
    sanitize_context,
)
from azworxquant.v6.markets import (
    CCXTReadOnlyAdapter,
    FOREX_METALS_SPECS,
    SolanaMarketAdapter,
)
from azworxquant.v6.runtime import build_fixture_ledger
from tests.test_v6_mission08 import _sample_record


class _MockGatewayHandler(BaseHTTPRequestHandler):
    mode = "ok"
    seen_auth: list[str] = []

    def log_message(self, format, *args):
        return

    def do_GET(self):
        if self.path == "/v1/models":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"data": [{"id": "mock-model-a"}, {"id": "mock-model-b"}]}).encode())
            return
        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        self.seen_auth.append(self.headers.get("Authorization", ""))
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        if self.mode == "auth_error":
            self.send_response(401)
            self.end_headers()
            self.wfile.write(b"invalid key sk-secret-token-9999")
            return
        if self.mode == "rate_limit":
            self.send_response(429)
            self.end_headers()
            return
        if self.mode == "timeout":
            time.sleep(0.35)
            try:
                self.send_response(200)
                self.end_headers()
            except OSError:
                pass
            return
        if self.mode == "invalid_json":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps({"choices": [{"message": {"content": "not-json"}}]}).encode())
            return
        if self.mode == "mutable_risk":
            content = json.dumps({"summary": "override", "limits_mutable": True})
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps({"choices": [{"message": {"content": content}}]}).encode())
            return

        content = json.dumps({
            "summary": f"Analyzed via {body['model']}",
            "limits_mutable": False,
        })
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"choices": [{"message": {"content": content}}]}).encode())


class TestMission10(unittest.TestCase):
    def test_example_config_and_security_policies(self) -> None:
        cfg = load_ai_config(Path("configs/ai_provider.example.json"))
        self.assertEqual(cfg.provider_name, "9router")
        self.assertFalse(cfg.external_inference_enabled)
        self.assertFalse(cfg.paid_usage_permitted)
        self.assertFalse(cfg.non_loopback_approved)

        with self.assertRaises(ValueError):
            AIProviderConfig(api_base_url="https://api.openrouter.ai/api/v1", non_loopback_approved=False)

    def test_mock_http_provider_lifecycle_errors_budget_and_redaction(self) -> None:
        server = ThreadingHTTPServer(("127.0.0.1", 0), _MockGatewayHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{server.server_port}/v1"
            _, rec = _sample_record()
            ctx = {
                "strategy": "S2",
                "dataset": "a" * 64,
                "record": rec,
                "prior_episodes": [],
            }
            sanitized = sanitize_context(ctx)
            self.assertNotIn("evaluate", sanitized)

            with patch.dict(os.environ, {"AZWORX_AI_API_KEY": "sk-secret-token-9999"}):
                cfg = AIProviderConfig(
                    provider_name="9router",
                    api_base_url=base,
                    default_model="mock-model-a",
                    role_models={"RiskReviewer": "mock-model-b"},
                    request_budget=3,
                    timeout_seconds=0.15,
                    max_retries=0,
                    external_inference_enabled=True,
                )
                prov = UniversalAIProvider(cfg)
                disc = prov.discover_models()
                self.assertTrue(disc["ok"])
                self.assertEqual(disc["models"], ["mock-model-a", "mock-model-b"])

                _MockGatewayHandler.mode = "ok"
                op = prov.synthesize("RiskReviewer", ctx)
                self.assertIn("mock-model-b", op["provider"])
                self.assertFalse(op["limits_mutable"])

                _MockGatewayHandler.mode = "auth_error"
                op_auth = prov.synthesize("MacroAnalyst", ctx)
                self.assertTrue(op_auth["fallback_reason"].startswith("auth_error"))
                self.assertNotIn("sk-secret-token-9999", json.dumps(prov.usage_report()))

                _MockGatewayHandler.mode = "timeout"
                op_to = prov.synthesize("MacroAnalyst", ctx)
                self.assertEqual(op_to["fallback_reason"], "timeout")

                # Budget of 3 is now exhausted
                op_budget = prov.synthesize("MacroAnalyst", ctx)
                self.assertEqual(op_budget["fallback_reason"], "budget_exhausted")

                # Invalid JSON & mutable_risk both fall back deterministically
                prov2 = UniversalAIProvider(cfg)
                _MockGatewayHandler.mode = "invalid_json"
                self.assertTrue(prov2.synthesize("MacroAnalyst", ctx)["fallback_reason"].startswith("invalid_response"))
                _MockGatewayHandler.mode = "mutable_risk"
                self.assertTrue(prov2.synthesize("RiskReviewer", ctx)["fallback_reason"].startswith("invalid_response"))
                _MockGatewayHandler.mode = "rate_limit"
                self.assertTrue(prov2.synthesize("MacroAnalyst", ctx)["fallback_reason"].startswith("rate_limit"))

                # Public summary never leaks API key
                pub = json.dumps(cfg.public_summary())
                self.assertNotIn("sk-secret-token-9999", pub)
        finally:
            server.shutdown()
            server.server_close()

    def test_non_overlapping_dev_holdout_no_future_structure_and_code_hash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.sqlite"
            seeded = build_fixture_ledger(ledger)
            self.assertNotEqual(seeded["code_sha256"], seeded["dataset_sha256"])
            runs = seeded["runs"]

            with closing(sqlite3.connect(ledger)) as db:
                dev_row = json.loads(
                    db.execute("SELECT evidence FROM simulation_run WHERE id = ?", (runs["S2:window-a:dev"],)).fetchone()[0]
                )
                hold_row = json.loads(
                    db.execute("SELECT evidence FROM simulation_run WHERE id = ?", (runs["S2:window-a:holdout"],)).fetchone()[0]
                )
            dev_times = {row["utc"] for row in dev_row["equity"]}
            hold_times = {row["utc"] for row in hold_row["equity"]}
            self.assertTrue(dev_times.isdisjoint(hold_times))
            if dev_row["equity"] and dev_row["structure"]:
                max_dev_utc = max(row["utc"] for row in dev_row["equity"])
                self.assertLessEqual(max(s["available_at"] for s in dev_row["structure"]), max_dev_utc)

    def test_multi_market_contracts_and_operator_dashboard(self) -> None:
        self.assertEqual(set(FOREX_METALS_SPECS), {"XAU/USD", "EUR/USD", "GBP/USD"})

        ccxt = CCXTReadOnlyAdapter()
        self.assertFalse(ccxt.can_submit_orders)
        btc = ccxt.map_market_metadata({"symbol": "BTC/USDT", "exchange": "binance", "precision": {"price": 2}})
        quote = ccxt.normalize_ticker({"timestamp": 1733529600000, "bid": "98000.10", "ask": "98000.50"}, btc, "0" * 64)
        self.assertEqual(quote.bid, Decimal("98000.10"))

        sol = SolanaMarketAdapter()
        self.assertFalse(sol.can_create_wallet)
        self.assertFalse(sol.can_submit_transactions)
        inst, tok = sol.normalize_token({
            "mint": "So11111111111111111111111111111111111111112",
            "symbol": "MEME",
            "decimals": 6,
            "pool_address": "Pool111111111111111111111111111111111111111",
            "provider_provenance": "synthetic-dexscreener-fixture",
            "price_usd": "0.001234",
            "mint_authority_revoked": True,
            "freeze_authority_revoked": True,
            "top10_holder_pct": "18.5",
            "liquidity_usd": "45000",
        })
        self.assertEqual(inst.market_class, "solana_memecoin")
        self.assertTrue(tok.risk.passes_basic_checks)

        # Dashboard operator panel renders without exposing secrets
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.sqlite"
            seeded = build_fixture_ledger(ledger)
            bundle = b"window.LightweightCharts={createChart:()=>({addSeries:()=>({setData:()=>{}}),timeScale:()=>({fitContent:()=>{}})}),createSeriesMarkers:()=>({setMarkers:()=>{}}),CandlestickSeries:'c',LineSeries:'l'};"
            lic = b"Apache-2.0"
            with patch.dict(os.environ, {"AZWORX_AI_API_KEY": "sk-never-in-html"}):
                cfg = load_ai_config(Path("configs/ai_provider.example.json"))
                with patch.multiple(dash, BUNDLE_SHA256=checksum(bundle), LICENSE_SHA256=checksum(lic)):
                    html = dash.render(
                        ledger,
                        seeded["runs"]["S0:window-a:holdout"],
                        bundle,
                        lic,
                        provider_status=cfg.public_summary(),
                    ).decode("utf-8")
            self.assertIn('id="operator"', html)
            self.assertIn("9router", html)
            self.assertNotIn("sk-never-in-html", html)


if __name__ == "__main__":
    unittest.main()
