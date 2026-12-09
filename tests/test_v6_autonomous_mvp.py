"""Tests for the V6 Autonomous Trading MVP (Trading Gateway, Paper Engine, Workstation)."""

from decimal import Decimal
from pathlib import Path
import tempfile
import unittest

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
