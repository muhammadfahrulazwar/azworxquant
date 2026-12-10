"""Property 3: synthetic Candle_Service bars are OHLC-valid, ordered, aligned and closed.

Feature: application-completion, Property 3: Candle OHLC and ordering invariant
Validates: Requirements 6.1
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from functools import lru_cache
from importlib.util import find_spec
import os
import unittest

HAVE_DEPS = find_spec("hypothesis") is not None and find_spec("fastapi") is not None
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def _missing_dependencies():
    if os.environ.get("AQ_REQUIRE_TERMINAL") == "1":
        raise AssertionError("pinned terminal dependencies (hypothesis, fastapi) required")
    raise unittest.SkipTest("optional hypothesis/fastapi dependencies unavailable")


if HAVE_DEPS:
    from hypothesis import given, settings, strategies as st

    from azworxquant.v6 import terminal_market

    SYNTHETIC_TRIPLES = sorted(t for t in terminal_market.CANDLE_ALLOWLIST if t[0] == "synthetic")

    @lru_cache(maxsize=None)
    def full_bars(minutes: int) -> tuple:
        """Reference: every closed bar of the fixture session for one timeframe."""
        return tuple(terminal_market.synthetic_candles(minutes, terminal_market.MAX_CANDLES))

    @lru_cache(maxsize=None)
    def session_end() -> datetime:
        from azworxquant.v6.strategy_lab import fixture

        _recipe, sessions = fixture()
        return sessions[-1].end  # the session terminal_market aggregates

    class CandleProperty3Tests(unittest.TestCase):
        @settings(max_examples=200, deadline=None, derandomize=True, database=None)
        @given(triple=st.sampled_from(SYNTHETIC_TRIPLES),
               limit=st.integers(min_value=1, max_value=terminal_market.MAX_CANDLES))
        def test_synthetic_bars_ohlc_ordered_aligned_closed(self, triple, limit):
            """Feature: application-completion, Property 3: Candle OHLC and ordering invariant.

            Validates: Requirements 6.1
            """
            source, symbol, minutes = triple
            request = terminal_market.validate_candle_request(source, symbol, str(minutes), str(limit))
            self.assertEqual(request, (source, symbol, minutes, limit))

            bars = terminal_market.synthetic_candles(minutes, limit)
            reference = full_bars(minutes)
            self.assertTrue(reference, "fixture produced no closed bars")
            self.assertEqual(len(bars), min(limit, len(reference)))
            self.assertEqual(bars, list(reference[-len(bars):]))

            width = timedelta(minutes=minutes)
            end = session_end()
            previous = None
            for bar in bars:
                o, h, l, c = (Decimal(bar[key]) for key in ("open", "high", "low", "close"))
                self.assertTrue(all(v.is_finite() for v in (o, h, l, c)), bar)
                self.assertTrue(0 < l <= min(o, c) <= max(o, c) <= h, bar)
                start = datetime.fromisoformat(bar["start_utc"])
                self.assertIsNotNone(start.tzinfo, bar)
                self.assertEqual(start.utcoffset(), timedelta(0), bar)
                self.assertEqual((start - EPOCH) % width, timedelta(0), bar)
                self.assertLessEqual(start + width, end, bar)
                if previous is not None:
                    self.assertLess(previous, start, bar)
                previous = start
else:
    class CandleProperty3Tests(unittest.TestCase):
        def test_synthetic_bars_ohlc_ordered_aligned_closed(self):
            _missing_dependencies()


if __name__ == "__main__":
    unittest.main()
