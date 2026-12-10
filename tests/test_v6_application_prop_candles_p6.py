"""Property 6: public Binance candle bars are closed, bounded and OHLC-valid.

Feature: application-completion, Property 6: Public bars are closed, bounded, and valid
Validates: Requirements 6.4
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from importlib.util import find_spec
import os
import unittest

HAVE_DEPS = find_spec("hypothesis") is not None and find_spec("fastapi") is not None
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
MINUTE_MS = 60_000


def _missing_dependencies():
    if os.environ.get("AQ_REQUIRE_TERMINAL") == "1":
        raise AssertionError("pinned terminal dependencies (hypothesis, fastapi) required")
    raise unittest.SkipTest("optional hypothesis/fastapi dependencies unavailable")


class FakeExchange:
    """Read-only stand-in for a CCXT exchange; records every ``fetch_ohlcv`` call."""

    def __init__(self, rows, honor_limit):
        self.rows, self.honor_limit, self.calls = rows, honor_limit, []

    def fetch_ohlcv(self, symbol, timeframe, limit=None):
        self.calls.append((symbol, timeframe, limit))
        if self.honor_limit and limit is not None:
            return list(self.rows[-limit:])  # real CCXT returns at most ``limit`` newest rows
        return list(self.rows)  # misbehaving upstream: ignores the limit


def _price(value):
    """Reference price parser: a finite-or-not Decimal, or None for a malformed value."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, Decimal):
        return value
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, float):
        return Decimal(repr(value))
    if isinstance(value, str):
        try:
            return Decimal(value)
        except InvalidOperation:
            return None
    return None


def reference_bars(rows, now, limit):
    """Independent oracle: newest ``min(limit, 200)`` valid closed rows, ascending.

    Duplicate rule: a timestamp carried by two or more rows that each pass every
    validity check is dropped entirely (all copies); a malformed or open copy does
    not disqualify a single valid copy of the same timestamp.
    """
    now_ms = (now - EPOCH) // timedelta(milliseconds=1)
    accepted: dict[int, list[dict[str, str]]] = {}
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) < 5:
            continue
        stamp = row[0]
        if type(stamp) is not int or stamp < 0 or stamp % MINUTE_MS or stamp + MINUTE_MS > now_ms:
            continue
        prices = [_price(value) for value in row[1:5]]
        if any(p is None or not p.is_finite() for p in prices):
            continue
        o, h, l, c = prices
        if not (0 < l <= min(o, c) <= max(o, c) <= h):
            continue
        accepted.setdefault(stamp, []).append({
            "start_utc": (EPOCH + timedelta(milliseconds=stamp)).isoformat(),
            "open": str(o), "high": str(h), "low": str(l), "close": str(c)})
    unique = [copies[0] for stamp, copies in sorted(accepted.items()) if len(copies) == 1]
    count = min(limit, 200)
    return unique[-count:], {s for s, copies in accepted.items() if len(copies) == 1}


if HAVE_DEPS:
    from hypothesis import given, settings, strategies as st

    from azworxquant.v6 import terminal_market

    NOW = st.datetimes(min_value=datetime(2020, 1, 1), max_value=datetime(2030, 1, 1),
                       timezones=st.just(timezone.utc))
    GOOD_PRICE = st.decimals(min_value=Decimal("0.01"), max_value=Decimal("100000"), places=2)
    JUNK_PRICE = st.one_of(
        st.none(), st.booleans(), st.just(0), st.integers(-1000, -1),
        st.sampled_from([float("nan"), float("inf"), float("-inf"), -1.5, 0.0]),
        st.sampled_from(["", "abc", "NaN", "Infinity", "-5", "0", "1e999999999"]),
        st.decimals(allow_nan=True, allow_infinity=True), st.lists(st.integers(), max_size=1))

    def as_repr(draw, value: Decimal):
        """Serialize a good Decimal the way an upstream might: Decimal, float, int or string."""
        kind = draw(st.sampled_from(["decimal", "str", "float", "int"]))
        if kind == "str":
            return str(value)
        if kind == "float":
            return float(value)
        if kind == "int":
            return int(value) if value >= 1 else str(value)
        return value

    @st.composite
    def stamp_for(draw, base_ms):
        kind = draw(st.sampled_from(["closed"] * 6 + ["open", "future", "misaligned", "float",
                                                       "str", "none", "bool", "negative"]))
        slot = base_ms - MINUTE_MS * draw(st.integers(1, 260))  # closed, aligned
        if kind == "closed":
            return slot
        if kind == "open":
            return base_ms  # aligned bar still forming: base + 60s > now
        if kind == "future":
            return base_ms + MINUTE_MS * draw(st.integers(1, 5))
        if kind == "misaligned":
            return slot + draw(st.integers(1, MINUTE_MS - 1))
        if kind == "float":
            return float(slot)
        if kind == "str":
            return str(slot)
        if kind == "none":
            return None
        if kind == "bool":
            return draw(st.booleans())
        return -MINUTE_MS * draw(st.integers(1, 10))

    @st.composite
    def ohlc_for(draw):
        kind = draw(st.sampled_from(["valid"] * 5 + ["high_below_low", "open_outside", "junk"]))
        if kind == "junk":
            return [draw(st.one_of(GOOD_PRICE, JUNK_PRICE)) for _ in range(4)]
        values = sorted(draw(st.lists(GOOD_PRICE, min_size=4, max_size=4)))
        low, a, b, high = values
        o, c = draw(st.permutations([a, b]))
        if kind == "high_below_low" and high > low:
            low, high = high, low
        elif kind == "open_outside":
            o = high + Decimal("1")
        return [as_repr(draw, v) for v in (o, high, low, c)]

    @st.composite
    def row_for(draw, base_ms):
        stamp = draw(stamp_for(base_ms))
        row = [stamp, *draw(ohlc_for()), draw(st.integers(0, 10_000))]
        shape = draw(st.sampled_from(["list"] * 8 + ["tuple", "short", "none", "dict"]))
        if shape == "tuple":
            return tuple(row)
        if shape == "short":
            return row[:draw(st.integers(0, 4))]
        if shape == "none":
            return None
        if shape == "dict":
            return {"timestamp": stamp}
        return row

    @st.composite
    def scenario(draw):
        now = draw(NOW)
        now_ms = (now - EPOCH) // timedelta(milliseconds=1)
        base_ms = now_ms - now_ms % MINUTE_MS  # start of the still-open bar
        rows = draw(st.lists(row_for(base_ms), max_size=250))
        if draw(st.booleans()):  # dense run of valid closed bars so the 200 cap binds
            run = draw(st.integers(150, 250))
            rows += [[base_ms - MINUTE_MS * k, "100.5", "101", "99.5", "100", 1] for k in range(1, run + 1)]
        if rows and draw(st.booleans()):  # inject exact duplicates of existing rows
            rows += draw(st.lists(st.sampled_from(rows), max_size=5))
        rows = draw(st.permutations(rows))
        if draw(st.booleans()):  # always a trailing not-yet-closed bar
            rows.append([base_ms, "10", "11", "9", "10.5", 1])
        return now, rows

    class CandleProperty6Tests(unittest.TestCase):
        @settings(max_examples=200, deadline=None, derandomize=True, database=None)
        @given(case=scenario(), limit=st.integers(min_value=1, max_value=250),
               honor_limit=st.booleans())
        def test_public_bars_closed_bounded_valid(self, case, limit, honor_limit):
            """Feature: application-completion, Property 6: Public bars are closed, bounded, and valid.

            Validates: Requirements 6.4
            """
            now, rows = case
            exchange = FakeExchange(rows, honor_limit)
            bars = terminal_market.public_candles(exchange, 1, limit, now)

            self.assertEqual(exchange.calls, [("BTC/USDT", "1m", min(limit + 1, 201))])
            served = exchange.rows[-exchange.calls[0][2]:] if honor_limit else rows
            expected, valid_stamps = reference_bars(served, now, limit)
            self.assertEqual(bars, expected)
            if not honor_limit and limit > 200 and len(valid_stamps) > 200:
                self.assertEqual(len(bars), 200)  # cap binds even when upstream ignores limit

            self.assertLessEqual(len(bars), 200)
            self.assertLessEqual(len(bars), limit)
            now_ms = (now - EPOCH) // timedelta(milliseconds=1)
            previous = None
            for bar in bars:
                start = datetime.fromisoformat(bar["start_utc"])
                self.assertEqual(start.utcoffset(), timedelta(0), bar)
                stamp = (start - EPOCH) // timedelta(milliseconds=1)
                self.assertEqual(stamp % MINUTE_MS, 0, bar)
                self.assertLessEqual(stamp + MINUTE_MS, now_ms, bar)  # closed
                self.assertIn(stamp, valid_stamps, bar)  # traces to exactly one valid input row
                o, h, l, c = (Decimal(bar[key]) for key in ("open", "high", "low", "close"))
                self.assertTrue(all(v.is_finite() for v in (o, h, l, c)), bar)
                self.assertTrue(0 < l <= min(o, c) <= max(o, c) <= h, bar)
                if previous is not None:
                    self.assertLess(previous, stamp, bar)
                previous = stamp
else:
    class CandleProperty6Tests(unittest.TestCase):
        def test_public_bars_closed_bounded_valid(self):
            _missing_dependencies()


if __name__ == "__main__":
    unittest.main()
