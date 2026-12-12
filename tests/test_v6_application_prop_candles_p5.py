"""Property 5: synthetic Candle_Service bars equal a direct ``CandleAggregator`` reference.

Feature: application-completion, Property 5: Synthetic candles equal the reference aggregator
Validates: Requirements 6.3
"""

from datetime import datetime, timedelta
from decimal import Decimal
from functools import lru_cache
from importlib.util import find_spec
import os
import unittest

HAVE_DEPS = find_spec("hypothesis") is not None and find_spec("fastapi") is not None


def _missing_dependencies():
    if os.environ.get("AQ_REQUIRE_TERMINAL") == "1":
        raise AssertionError("pinned terminal dependencies (hypothesis, fastapi) required")
    raise unittest.SkipTest("optional hypothesis/fastapi dependencies unavailable")


def _semantic(bars) -> list[tuple]:
    """Serialized bars -> (start datetime, Decimal OHLC) tuples, so comparison is about values."""
    rows = []
    for bar in bars:
        start = datetime.fromisoformat(bar["start_utc"])
        if start.utcoffset() != timedelta(0):
            raise AssertionError(f"non-UTC bar start: {bar}")
        rows.append((start, *(Decimal(bar[key]) for key in ("open", "high", "low", "close"))))
    return rows


if HAVE_DEPS:
    from hypothesis import given, settings, strategies as st

    from azworxquant.v6 import terminal_market
    from azworxquant.v6.candles import CandleAggregator
    from azworxquant.v6.strategy_lab import fixture

    SYNTHETIC_TRIPLES = sorted(t for t in terminal_market.CANDLE_ALLOWLIST if t[0] == "synthetic")

    @lru_cache(maxsize=None)
    def reference_bars(minutes: int) -> tuple:
        """Independent reference: every closed bar of the latest verified fixture session."""
        _recipe, sessions = fixture()
        aggregator = CandleAggregator()
        closed = []
        for tick in sessions[-1].ticks:
            closed.extend(bar for bar in aggregator.add(tick) if bar.minutes == minutes)
        return tuple((bar.start, bar.open, bar.high, bar.low, bar.close) for bar in closed)

    class CandleProperty5Tests(unittest.TestCase):
        @settings(max_examples=200, deadline=None, derandomize=True, database=None)
        @given(triple=st.sampled_from(SYNTHETIC_TRIPLES),
               limit=st.integers(min_value=1, max_value=terminal_market.MAX_CANDLES))
        def test_synthetic_bars_equal_reference_aggregator(self, triple, limit):
            """Feature: application-completion, Property 5: Synthetic candles equal the reference aggregator.

            Validates: Requirements 6.3
            """
            source, symbol, minutes = triple
            reference = list(reference_bars(minutes))
            self.assertTrue(reference, "fixture produced no closed bars")
            expected = reference[-limit:]

            self.assertEqual(_semantic(terminal_market.synthetic_candles(minutes, limit)), expected)

            response = terminal_market.candle_response(source, symbol, minutes, limit)
            self.assertEqual(response["provenance"], "SYNTHETIC")
            self.assertEqual((response["source"], response["symbol"], response["timeframe"]),
                             (source, symbol, minutes))
            self.assertEqual(_semantic(response["bars"]), expected)
            for bar in response["bars"]:  # a per-bar label, if present, must not contradict
                self.assertIn(bar.get("provenance", "SYNTHETIC"), ("SYNTHETIC",), bar)
else:
    class CandleProperty5Tests(unittest.TestCase):
        def test_synthetic_bars_equal_reference_aggregator(self):
            _missing_dependencies()


if __name__ == "__main__":
    unittest.main()
