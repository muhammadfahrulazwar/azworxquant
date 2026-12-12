"""Tests for the V6 Autonomous Trading MVP (Trading Gateway, Paper Engine, Workstation)."""

from decimal import Decimal
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from azworxquant.v6.paper_engine import EngineConfig, PaperTradingEngine
from azworxquant.v6.trading_gateway import (
    CCXTConnector,
    MT5Connector,
    PaperConnector,
    SolanaRPCConnector,
)


class TradingGatewayTests(unittest.TestCase):
    def test_paper_connector_ready(self):
        status = PaperConnector(Decimal("10000.00")).status()
        self.assertTrue(status.connected)
        self.assertEqual(status.mode, "paper")
        self.assertFalse(status.capabilities.live_execution)
        self.assertTrue(status.capabilities.paper_execution)

    def test_mt5_connector_fail_closed_when_unconfigured(self):
        status = MT5Connector().status()
        self.assertFalse(status.connected)
        self.assertEqual(status.mode, "unavailable")
        self.assertFalse(status.capabilities.live_execution)

    def test_ccxt_connector_fail_closed_or_readonly(self):
        status = CCXTConnector(exchange_id="binance", testnet=True).status()
        self.assertFalse(status.capabilities.live_execution)
        self.assertIn(status.mode, ("unavailable", "read-only", "testnet"))

    def test_solana_connector_requires_public_wallet(self):
        status = SolanaRPCConnector(wallet_address="").status()
        self.assertFalse(status.connected)
        self.assertEqual(status.mode, "unavailable")
        self.assertTrue(status.capabilities.wallet_monitoring)


class PaperTradingEngineTests(unittest.TestCase):
    def test_retries_and_protective_exits_preserve_the_right_lot(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "paper.sqlite3"
            engine = PaperTradingEngine(path, EngineConfig(allow_short=False))
            engine.set_operating_mode("semi-auto")
            created = "2026-12-10T01:00:00+00:00"
            filled = "2026-12-10T01:05:00+00:00"
            with patch("azworxquant.v6.paper_engine._utc_now", return_value=created):
                first = engine.submit_signal(
                    symbol="XAU/USD", decision="BUY", price=Decimal("2000"), qty=Decimal("0.5"),
                    client_order_id="pending-1",
                )
            order_id = first["order_id"]
            self.assertEqual(engine.approve_order(order_id, Decimal("NaN"))["status"], "rejected")
            self.assertEqual(engine.get_summary()["orders"][0]["status"], "PENDING_APPROVAL")
            with patch("azworxquant.v6.paper_engine._utc_now", return_value=filled):
                self.assertEqual(engine.approve_order(order_id)["order_id"], order_id)
            order = engine.get_summary()["orders"][0]
            self.assertEqual((order["created_utc"], order["filled_utc"]), (created, filled))
            self.assertEqual(engine.approve_order(order_id)["status"], "not_found")

            engine.set_operating_mode("autonomous")
            signal = dict(symbol="XAU/USD", decision="BUY", price=Decimal("2000"), qty=Decimal("0.4"),
                          stop_loss=Decimal("1950"), client_order_id="protected-1")
            engine.submit_signal(**signal)
            self.assertEqual(engine.submit_signal(**signal)["status"], "duplicate_ignored")
            positions = engine.get_summary()["open_positions"]
            protected = next(p for p in positions if p["stop_loss"])
            unprotected = next(p for p in positions if not p["stop_loss"])
            exit_item, = engine.check_protective_exits("XAU/USD", Decimal("1940"))
            self.assertEqual(exit_item["position_id"], protected["position_id"])
            self.assertEqual(exit_item["result"]["status"], "filled")
            self.assertEqual(engine.check_protective_exits("XAU/USD", Decimal("1940")), [])

            sell = engine.submit_signal(
                symbol="XAU/USD", decision="SELL", price=Decimal("2000"), qty=Decimal("1"),
                client_order_id="oversized-close",
            )
            self.assertEqual(sell["status"], "filled")
            summary = PaperTradingEngine(path).get_summary()
            recorded = next(o for o in summary["orders"] if o["client_order_id"] == "oversized-close")
            self.assertEqual(recorded["qty"], "0.5")
            self.assertEqual(recorded["fee"], "0.4999")
            self.assertEqual(summary["open_positions"], [])
            self.assertIn(unprotected["position_id"], {p["position_id"] for p in summary["closed_positions"]})
            engine.emergency_stop()
            reset = engine.reset_account()
            self.assertTrue(reset["emergency_stopped"])
            self.assertEqual(reset["operating_mode"], "manual")

    def test_drawdown_blocks_new_exposure_and_allows_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = PaperTradingEngine(Path(tmp) / "paper.sqlite3", EngineConfig(allow_short=False))
            engine.set_operating_mode("autonomous")
            initial = engine.submit_signal(
                symbol="XAU/USD", decision="BUY", price=Decimal("2000"), qty=Decimal("1"),
            )
            self.assertEqual(initial["status"], "filled")
            engine.mark_to_market("XAU/USD", Decimal("400"))
            self.assertGreaterEqual(Decimal(engine.get_summary()["drawdown_pct"]), Decimal("15"))
            rejected = engine.submit_signal(
                symbol="XAU/USD", decision="BUY", price=Decimal("400"), qty=Decimal("1"),
            )
            self.assertEqual(rejected["reason"], "Maximum drawdown limit reached")
            position, = engine.get_summary()["open_positions"]
            self.assertEqual(engine.close_position(position["position_id"])["status"], "filled")

    def test_manual_semi_auto_autonomous_lifecycle_and_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "paper.sqlite3"
            engine = PaperTradingEngine(db_path, EngineConfig(starting_balance=Decimal("10000.00")))

            # 1. Manual mode: signal only
            res_manual = engine.submit_signal(
                symbol="XAU/USD",
                decision="BUY",
                price=Decimal("2650.00"),
                qty=Decimal("0.5"),
                reason="Manual signal",
            )
            self.assertEqual(res_manual["status"], "signal_only")

            # 2. Semi-auto mode: pending approval -> approve
            engine.set_operating_mode("semi-auto")
            res_semi = engine.submit_signal(
                symbol="XAU/USD",
                decision="BUY",
                price=Decimal("2650.00"),
                qty=Decimal("0.5"),
                reason="Semi-auto intent",
                client_order_id="cid-semi-1",
            )
            self.assertEqual(res_semi["status"], "pending_approval")
            res_app = engine.approve_order(res_semi["order_id"], current_price=Decimal("2650.00"))
            self.assertEqual(res_app["status"], "filled")

            # 3. Duplicate order prevention
            res_dup = engine.submit_signal(
                symbol="XAU/USD",
                decision="BUY",
                price=Decimal("2650.00"),
                qty=Decimal("0.5"),
                client_order_id="cid-semi-1",
            )
            self.assertEqual(res_dup["status"], "duplicate_ignored")

            # 4. Autonomous mode: close position with profit
            engine.set_operating_mode("autonomous")
            res_close = engine.submit_signal(
                symbol="XAU/USD",
                decision="SELL",
                price=Decimal("2660.00"),
                qty=Decimal("0.5"),
                reason="Take profit",
            )
            self.assertEqual(res_close["status"], "filled")

            summary = engine.get_summary()
            self.assertEqual(len(summary["open_positions"]), 0)
            self.assertEqual(len(summary["closed_positions"]), 1)
            self.assertGreater(Decimal(summary["realized_pnl"]), Decimal("0"))
            self.assertEqual(summary["win_rate_pct"], 100.0)

            # 5. Restart recovery from SQLite
            restarted = PaperTradingEngine(db_path)
            s2 = restarted.get_summary()
            self.assertEqual(s2["operating_mode"], "autonomous")
            self.assertEqual(s2["realized_pnl"], summary["realized_pnl"])

            # 6. Emergency stop
            restarted.submit_signal(
                symbol="BTC/USDT",
                decision="BUY",
                price=Decimal("95000.00"),
                qty=Decimal("0.01"),
            )
            stopped = restarted.emergency_stop({"BTC/USDT": Decimal("95000.00")})
            self.assertTrue(stopped["emergency_stopped"])
            self.assertEqual(stopped["operating_mode"], "manual")
            self.assertEqual(len(stopped["open_positions"]), 0)


if __name__ == "__main__":
    unittest.main()
