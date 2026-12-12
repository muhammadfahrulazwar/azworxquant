"""Watchlist quote endpoint: per-entry provenance, failure isolation, runner separation."""

from __future__ import annotations

from importlib.util import find_spec
import json
import os
from pathlib import Path
import tempfile
import unittest
import urllib.request

from tests.test_v6_mission18 import Client, live

PRICE_KEYS = ("price", "bid", "ask", "timestamp_utc")


def require_terminal():
    if find_spec("fastapi") is None or find_spec("uvicorn") is None:
        if os.environ.get("AQ_REQUIRE_TERMINAL") == "1":
            raise AssertionError("pinned terminal dependencies required")
        raise unittest.SkipTest("optional terminal dependencies unavailable")


class WatchlistEntryTests(unittest.TestCase):
    def setUp(self):
        require_terminal()
        from azworxquant.v6 import terminal_trading
        from azworxquant.v6.trading_gateway import SyntheticMarketAdapter

        self.tt = terminal_trading
        self.adapter = SyntheticMarketAdapter

    def test_defaults_are_available_before_catalog_discovery(self):
        self.assertEqual(self.tt.WATCHLIST, (("XAU/USD", "synthetic"), ("BTC/USDT", "binance")))

    def test_ok_synthetic_entry_copies_quote_verbatim(self):
        adapter = self.adapter()
        quote = self.adapter().fetch_quote("XAU/USD")
        entry = self.tt.watchlist_entry("XAU/USD", "synthetic", {"synthetic": adapter.fetch_quote})
        self.assertEqual(entry["status"], "ok")
        self.assertEqual(entry["source_kind"], "synthetic")
        self.assertIs(entry["synthetic"], True)
        for key in ("price", "bid", "ask", "source", "provenance"):
            self.assertEqual(entry[key], quote[key])
        self.assertIsInstance(entry["price"], str)

    def test_missing_bid_ask_stay_none(self):
        quote = {"symbol": "BTC/USDT", "price": "95000.1", "bid": None, "ask": None,
                 "timestamp_utc": "2026-01-01T00:00:00+00:00", "source": "ccxt:binance:public-readonly",
                 "provenance": "ccxt-public-ticker", "synthetic": False}
        entry = self.tt.watchlist_entry("BTC/USDT", "binance", {"binance": lambda _s: quote})
        self.assertEqual(entry["status"], "ok")
        self.assertIsNone(entry["bid"])
        self.assertIsNone(entry["ask"])
        self.assertIs(entry["synthetic"], False)

    def test_import_error_is_ccxt_unavailable_without_prices(self):
        def missing(_symbol):
            raise ModuleNotFoundError("No module named 'ccxt'")

        entry = self.tt.watchlist_entry("BTC/USDT", "binance", {"binance": missing})
        self.assertEqual(entry, {"symbol": "BTC/USDT", "source_kind": "binance",
                                 "status": "unavailable", "error": "ccxt_unavailable"})

    def test_failures_never_leak_exception_text_or_prices(self):
        leak = "https://user:secret@example.invalid/api?key=abc"
        for exc in (ValueError(leak), ConnectionError(leak), RuntimeError(leak)):
            def failing(_symbol, exc=exc):
                raise exc

            entry = self.tt.watchlist_entry("BTC/USDT", "binance", {"binance": failing})
            self.assertEqual(entry["status"], "unavailable")
            self.assertEqual(entry["error"], "quote_unavailable")
            for key in (*PRICE_KEYS, "source", "provenance", "synthetic"):
                self.assertNotIn(key, entry)
            self.assertNotIn("secret", json.dumps(entry))

    def test_invalid_quote_shape_and_unknown_kind_are_unavailable(self):
        for readers in ({"binance": lambda _s: None}, {"binance": lambda _s: {"price": None}}, {}):
            entry = self.tt.watchlist_entry("BTC/USDT", "binance", readers)
            self.assertEqual(entry["status"], "unavailable")
            self.assertEqual(entry["error"], "quote_unavailable")
            for key in PRICE_KEYS:
                self.assertNotIn(key, entry)

    def test_build_watchlist_isolates_failures_per_entry(self):
        adapter = self.adapter()

        def broken(_symbol):
            raise ValueError("crossed")

        payload = self.tt.build_watchlist({"synthetic": adapter.fetch_quote, "binance": broken})
        self.assertIn("observed_utc", payload)
        xau, btc = payload["instruments"]
        self.assertEqual((xau["symbol"], xau["status"]), ("XAU/USD", "ok"))
        self.assertEqual((btc["symbol"], btc["status"], btc["error"]),
                         ("BTC/USDT", "unavailable", "quote_unavailable"))


class WatchlistEndpointTests(unittest.TestCase):
    def _get(self, client, path):
        with client.opener.open(urllib.request.Request(client.origin + path), timeout=12) as response:
            return response.code, json.load(response)

    def _watchlist(self, client):
        status, payload = self._get(client, "/api/trading/watchlist")
        self.assertEqual(status, 200)
        return {entry["symbol"]: entry for entry in payload["instruments"]}

    def test_watchlist_polling_does_not_advance_runner_feed(self):
        """Requirement 6.12: the watchlist synthetic adapter is separate from the runner feed.

        Runs network-free against a live terminal subprocess. Monkeypatching ccxt
        cannot cross the subprocess boundary, so the test skips when ccxt is
        installed (the BTC/USDT entry would then read the public network).
        """
        require_terminal()
        if find_spec("ccxt") is not None:
            self.skipTest("ccxt installed; public entry would require network")
        from azworxquant.v6.trading_gateway import SyntheticMarketAdapter

        polls = 6
        # Independent reference sequence of the deterministic synthetic adapter.
        reference = SyntheticMarketAdapter()
        expected = [reference.fetch_quote("XAU/USD")["price"] for _ in range(polls + 1)]
        runner_first_tick = SyntheticMarketAdapter().fetch_quote("XAU/USD")["price"]
        with tempfile.TemporaryDirectory() as temp, live(Path(temp)) as (origin, token):
            client = Client(origin)
            client.login(token)
            status, before = self._get(client, "/api/trading/autonomous/status")
            self.assertEqual(status, 200)
            ticks_before = before["ticks_processed"]
            self.assertEqual(ticks_before, 0)

            prices = []
            for _ in range(polls):
                by_symbol = self._watchlist(client)
                prices.append(by_symbol["XAU/USD"]["price"])
            # The watchlist adapter ticks on every poll, proving polling happened.
            self.assertEqual(prices, expected[:polls])
            self.assertGreater(len(set(prices)), 1)
            xau, btc = by_symbol["XAU/USD"], by_symbol["BTC/USDT"]
            self.assertEqual(xau["status"], "ok")
            self.assertIs(xau["synthetic"], True)
            self.assertTrue(xau["provenance"])
            self.assertTrue(xau["source"].startswith("synthetic"))
            self.assertEqual(btc["status"], "unavailable")
            self.assertEqual(btc["error"], "ccxt_unavailable")
            for key in PRICE_KEYS:
                self.assertNotIn(key, btc)

            status, after = self._get(client, "/api/trading/autonomous/status")
            self.assertEqual(status, 200)
            self.assertEqual(after["ticks_processed"], ticks_before)
            # The runner's own adapter is still on its first tick despite the polls.
            request = urllib.request.Request(
                origin + "/api/trading/autonomous/step", data=b"{}", method="POST",
                headers={"Origin": origin, "X-AQ-Local": "1", "Content-Type": "application/json"})
            with client.opener.open(request, timeout=12) as response:
                step = json.load(response)
            self.assertEqual(runner_first_tick, "2645.00")
            self.assertEqual(step["step"]["price"], runner_first_tick)
            self.assertEqual(step["runner"]["ticks_processed"], ticks_before + 1)

            # Inverse: the runner step does not consume a watchlist tick.
            self.assertEqual(self._watchlist(client)["XAU/USD"]["price"], expected[polls])


if __name__ == "__main__":
    unittest.main()
