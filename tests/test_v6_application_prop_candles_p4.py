"""Property 4: the candle allowlist alone decides admission of (source, symbol, timeframe).

Feature: application-completion, Property 4: Candle allowlist decides admission
Validates: Requirements 6.2

Oracle (mirrors the documented canonical parsing of ``validate_candle_request``):
``parse(v)`` is ``v`` when ``type(v) is int`` (bool excluded), ``int(v)`` when ``v`` is a
``str`` of 1-4 ASCII digits (so ``"01"``/``"0001"`` parse to 1), otherwise invalid.
A request is admitted iff ``source`` and ``symbol`` are ``str``, ``parse(timeframe)`` is
valid, ``(source, symbol, parse(timeframe)) in CANDLE_ALLOWLIST`` and ``parse(limit)`` is
valid with ``1 <= limit <= MAX_CANDLES``. Membership is decided on the parsed int, which
is exactly what the endpoint uses for the query string value.
"""

from decimal import Decimal
from importlib.util import find_spec
import os
import re
import unittest

HAVE_DEPS = find_spec("hypothesis") is not None and find_spec("fastapi") is not None


def _missing_dependencies():
    if os.environ.get("AQ_REQUIRE_TERMINAL") == "1":
        raise AssertionError("pinned terminal dependencies (hypothesis, fastapi) required")
    raise unittest.SkipTest("optional hypothesis/fastapi dependencies unavailable")


def parse_whole(value):
    """Reference parser: int (not bool) or 1-4 ASCII-digit string, else None."""
    if type(value) is int:
        return value
    if type(value) is str and len(value) <= 4 and value and all(c in "0123456789" for c in value):
        return int(value)
    return None


if HAVE_DEPS:
    from hypothesis import given, settings, strategies as st

    from azworxquant.v6 import terminal_market

    ALLOWLIST = sorted(terminal_market.CANDLE_ALLOWLIST)
    MAX = terminal_market.MAX_CANDLES

    def admitted(source, symbol, timeframe, limit) -> bool:
        minutes, count = parse_whole(timeframe), parse_whole(limit)
        return (type(source) is str and type(symbol) is str and minutes is not None
                and count is not None and (source, symbol, minutes) in terminal_market.CANDLE_ALLOWLIST
                and 1 <= count <= MAX)

    def timeframe_forms(minutes: int):
        """The int itself and every digit-string spelling of it accepted by the parser."""
        text = str(minutes)
        return st.sampled_from([minutes] + [text.zfill(width) for width in range(len(text), 5)])

    allowlisted = st.sampled_from(ALLOWLIST).flatmap(
        lambda t: st.tuples(st.just(t[0]), st.just(t[1]), timeframe_forms(t[2])))

    NEAR_SOURCES = ["synthetic", "binance", "Synthetic", "SYNTHETIC", " synthetic", "synthetic ",
                    "Binance", "binance ", "binance_vision", "ccxt", ""]
    NEAR_SYMBOLS = ["XAU/USD", "BTC/USDT", "xau/usd", " XAU/USD", "XAU/USD ", "XAUUSD", "XAU-USD",
                    "btc/usdt", "BTC/USD", "ETH/USDT", ""]
    NEAR_TIMEFRAMES = [1, 5, 15, 0, 2, -1, 60, 1440, 10_000, "1", "5", "15", "01", "0001", "00001",
                       "1.0", " 1", "1 ", "+1", "-1", "\uff11", "1\n", "", True, False, None, 1.0,
                       Decimal(1), b"1"]
    junk = st.one_of(st.none(), st.booleans(), st.integers(), st.floats(allow_nan=True), st.binary(max_size=4))

    sources = st.one_of(st.sampled_from(NEAR_SOURCES), st.text(max_size=12), junk)
    symbols = st.one_of(st.sampled_from(NEAR_SYMBOLS), st.text(max_size=12), junk)
    timeframes = st.one_of(st.sampled_from(NEAR_TIMEFRAMES), st.integers(min_value=-5, max_value=20),
                           st.from_regex(re.compile(r"[0-9]{1,6}", re.ASCII), fullmatch=True),
                           st.text(max_size=6), junk)
    triples = st.one_of(allowlisted, st.tuples(sources, symbols, timeframes))

    limits_any = st.one_of(st.integers(min_value=-5, max_value=MAX + 50),
                           st.integers(min_value=-5, max_value=MAX + 50).map(str),
                           st.sampled_from(["0200", "0201", "00001", "1.0", " 1", "", "+5", True, None, 5.0]),
                           st.text(max_size=5))

    class CandleProperty4Tests(unittest.TestCase):
        def check(self, source, symbol, timeframe, limit):
            expected = admitted(source, symbol, timeframe, limit)
            try:
                result = terminal_market.validate_candle_request(source, symbol, timeframe, limit)
            except ValueError as error:
                self.assertFalse(expected, (source, symbol, timeframe, limit))
                self.assertEqual(str(error), "unsupported_candle_request")
                return
            self.assertTrue(expected, (source, symbol, timeframe, limit))
            self.assertEqual(result, (source, symbol, parse_whole(timeframe), parse_whole(limit)))
            self.assertIn(result[:3], terminal_market.CANDLE_ALLOWLIST)

        @settings(max_examples=200, deadline=None, derandomize=True, database=None)
        @given(triple=triples, limit=st.sampled_from([MAX, str(MAX)]))
        def test_allowlist_membership_decides_admission(self, triple, limit):
            """Feature: application-completion, Property 4: Candle allowlist decides admission.

            Validates: Requirements 6.2
            """
            self.check(*triple, limit)

        @settings(max_examples=200, deadline=None, derandomize=True, database=None)
        @given(triple=allowlisted, limit=limits_any)
        def test_allowlisted_triple_admitted_iff_limit_in_bounds(self, triple, limit):
            """Feature: application-completion, Property 4: Candle allowlist decides admission.

            Validates: Requirements 6.2
            """
            self.check(*triple, limit)

        def test_every_allowlisted_triple_is_admitted(self):
            for source, symbol, minutes in ALLOWLIST:
                self.assertEqual(terminal_market.validate_candle_request(source, symbol, str(minutes), "1"),
                                 (source, symbol, minutes, 1))
else:
    class CandleProperty4Tests(unittest.TestCase):
        def test_allowlist_membership_decides_admission(self):
            _missing_dependencies()


if __name__ == "__main__":
    unittest.main()
