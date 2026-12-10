"""Read-only Candle_Service: allowlist, synthetic aggregation, closed public bars."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from importlib.util import find_spec
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


def require_fastapi():
    if find_spec("fastapi") is None:
        if os.environ.get("AQ_REQUIRE_TERMINAL") == "1":
            raise AssertionError("pinned terminal dependencies required")
        raise unittest.SkipTest("optional terminal dependencies unavailable")


def valid_ohlc(bar):
    o, h, l, c = (Decimal(bar[key]) for key in ("open", "high", "low", "close"))
    return 0 < l <= min(o, c) <= max(o, c) <= h


class FakeExchange:
    def __init__(self, rows):
        self.rows = rows
        self.calls = []

    def fetch_ohlcv(self, symbol, timeframe, limit=None):
        self.calls.append((symbol, timeframe, limit))
        return self.rows


NOW = datetime(2026, 2, 1, 12, 0, 30, tzinfo=timezone.utc)
NOW_MS = int(NOW.timestamp() * 1000)
LAST_CLOSED = NOW_MS - NOW_MS % 60_000 - 60_000


class CandleFunctionTests(unittest.TestCase):
    def setUp(self):
        require_fastapi()
        from azworxquant.v6 import terminal_market
        self.m = terminal_market

    def test_allowlist_rejects_unsupported_combinations(self):
        self.assertEqual(self.m.validate_candle_request("synthetic", "XAU/USD", "5"),
                         ("synthetic", "XAU/USD", 5, 200))
        self.assertEqual(self.m.validate_candle_request("binance", "BTC/USDT", 1, "10"),
                         ("binance", "BTC/USDT", 1, 10))
        for args in (("binance", "BTC/USDT", "5"), ("synthetic", "BTC/USDT", "1"),
                     ("kraken", "BTC/USDT", "1"), ("synthetic", "XAU/USD", "1.0"),
                     ("synthetic", "XAU/USD", "abc"), ("synthetic", "XAU/USD", ""),
                     ("synthetic", "XAU/USD", True), ("synthetic", "XAU/USD", "1", "0"),
                     ("synthetic", "XAU/USD", "1", "201")):
            with self.subTest(args=args), self.assertRaisesRegex(ValueError, "unsupported_candle_request"):
                self.m.validate_candle_request(*args)

    def test_synthetic_bars_are_closed_valid_and_ordered(self):
        from azworxquant.v6.strategy_lab import fixture
        _recipe, sessions = fixture()
        end = sessions[-1].end
        for minutes, expected in ((1, 63), (5, 12), (15, 4)):
            payload = self.m.candle_response("synthetic", "XAU/USD", minutes, 200)
            self.assertEqual(payload["provenance"], "SYNTHETIC")
            bars = payload["bars"]
            self.assertEqual(len(bars), expected)
            starts = [datetime.fromisoformat(bar["start_utc"]) for bar in bars]
            self.assertEqual(starts, sorted(set(starts)))
            for bar, start in zip(bars, starts):
                self.assertTrue(valid_ohlc(bar), bar)
                self.assertEqual(start.utcoffset(), timedelta(0))
                self.assertEqual(int(start.timestamp()) % (minutes * 60), 0)
                self.assertLessEqual(start + timedelta(minutes=minutes), end)
        self.assertEqual(len(self.m.synthetic_candles(1, 5)), 5)
        self.assertEqual(self.m.synthetic_candles(1, 5), self.m.synthetic_candles(1, 200)[-5:])

    def test_public_path_drops_open_and_malformed_rows(self):
        rows = [
            [LAST_CLOSED - 120_000, 100, 101, 99, 100.5, 3],
            [LAST_CLOSED - 60_000, "100", "100", "100", "100", 0],
            [LAST_CLOSED - 30_000, 100, 101, 99, 100, 1],      # misaligned
            [LAST_CLOSED - 180_000, 100, 99, 101, 100, 1],     # high < low
            [LAST_CLOSED - 240_000, "nan", 101, 99, 100, 1],   # non-finite
            [LAST_CLOSED - 300_000, 100, 101],                 # short row
            ["bad", 100, 101, 99, 100, 1],                     # bad timestamp
            [LAST_CLOSED, 100, 102, 98, 101, 2],
            [LAST_CLOSED + 60_000, 101, 103, 100, 102, 1],     # still open
        ]
        exchange = FakeExchange(rows)
        bars = self.m.public_candles(exchange, 1, 200, NOW)
        self.assertEqual(exchange.calls, [("BTC/USDT", "1m", 201)])
        self.assertEqual([bar["start_utc"] for bar in bars], [
            datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()
            for ms in (LAST_CLOSED - 120_000, LAST_CLOSED - 60_000, LAST_CLOSED)])
        self.assertTrue(all(valid_ohlc(bar) for bar in bars))
        self.assertEqual(len(self.m.public_candles(FakeExchange(rows), 1, 2, NOW)), 2)
        payload = self.m.candle_response("binance", "BTC/USDT", 1, 200,
                                         exchange_factory=lambda: FakeExchange(rows), now=NOW)
        self.assertEqual(payload["provenance"], "READ-ONLY MARKET")
        self.assertEqual(payload["bars"], bars)

    def test_public_path_caps_at_200_bars(self):
        rows = [[LAST_CLOSED - i * 60_000, 10, 11, 9, 10, 1] for i in range(250)]
        bars = self.m.public_candles(FakeExchange(rows), 1, 500, NOW)
        self.assertEqual(len(bars), 200)
        self.assertEqual(bars[-1]["start_utc"],
                         datetime.fromtimestamp(LAST_CLOSED / 1000, timezone.utc).isoformat())


class CandleEndpointTests(unittest.TestCase):
    def test_live_endpoint_allowlist_synthetic_and_unavailable_market(self):
        try:
            from test_v6_mission18 import Client, live  # discover("tests") layout
        except ModuleNotFoundError:
            from tests.test_v6_mission18 import Client, live
        with tempfile.TemporaryDirectory() as tmp, live(Path(tmp)) as (origin, token):
            client = Client(origin)
            client.login(token)
            status, body = client.call("/market/candles?source=kraken&symbol=BTC/USDT&timeframe=1")
            self.assertEqual((status, body), (400, {"error": "unsupported_candle_request"}))
            status, body = client.call("/market/candles?source=synthetic&symbol=XAU/USD&timeframe=x")
            self.assertEqual((status, body), (400, {"error": "unsupported_candle_request"}))
            status, body = client.call("/market/candles?source=synthetic&symbol=XAU/USD&timeframe=15&limit=3")
            self.assertEqual(status, 200)
            self.assertEqual(body["provenance"], "SYNTHETIC")
            self.assertEqual(len(body["bars"]), 3)
            self.assertTrue(all(valid_ohlc(bar) for bar in body["bars"]))
            if find_spec("ccxt") is None:  # dependency unavailable → fail closed, no bars
                status, body = client.call("/market/candles?source=binance&symbol=BTC/USDT&timeframe=1")
                self.assertEqual((status, body), (503, {"error": "candles_unavailable"}))

    def test_external_failure_maps_to_503(self):
        require_fastapi()
        from azworxquant.v6 import terminal_market
        captured = {}

        class App:
            def get(self, path):
                def register(fn):
                    captured[path] = fn
                    return fn
                return register

            post = get

        terminal_market.mount_market(App(), Path(tempfile.gettempdir()))
        route = captured["/api/v1/market/candles"]
        with patch("azworxquant.v6.trading_gateway._ccxt_public_exchange",
                   side_effect=ImportError("ccxt missing")):
            response = route(source="binance", symbol="BTC/USDT", timeframe="1", limit="200")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.body, b'{"error":"candles_unavailable"}')
        response = route(source="binance", symbol="BTC/USDT", timeframe="5", limit="200")
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
