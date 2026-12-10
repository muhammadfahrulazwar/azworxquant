"""Property 12: performance metrics partition and profit-factor labeling.

Feature: application-completion, Property 12: Performance metrics partition and profit-factor labeling
Validates: Requirements 3.5, 3.6, 13.3

Generated closed-position lists are passed to the browser-side ``AQ.portfolio.metrics``
in ``ui.js`` through ``page.evaluate`` and compared with an exact Python reference model.

Inputs mix realistic money strings (``str(Decimal)`` forms such as ``'12.50'``,
``'-3'``, ``'1E+2'``, ``'0E-8'``), arbitrary-scale decimal literals with exponents up to
the documented ``|exponent| <= 400`` bound, finite and non-finite JS numbers, and
values the parser must reject (``null``, ``''``, ``'NaN'``, ``'1,000'``, exponents past
the bound, non-ASCII digits, booleans, objects, missing keys, non-record positions).
List "modes" force the label branches: mixed, no losses, all breakeven, all invalid and
empty. JSON cannot carry ``undefined`` or non-finite numbers, so those travel as tagged
values ``{"$aq": ...}`` that the page rebuilds; finite numbers travel as Python ``repr``
strings rebuilt with ``Number()`` (exact for shortest round-trip forms, ``-0.0``
included).

Reference model (the documented ``portfolioMetrics`` contract):

* a position counts only when it is a plain object whose ``realized_pnl`` is a finite
  decimal: a finite number, or a string that after whitespace trimming is an ASCII
  decimal literal (``[+-]digits[.digits][e[+-]digits]``) with ``|exponent| <= 400``;
  every other position is ``unavailable``;
* ``wins``/``losses``/``breakeven`` partition the counted positions by sign, so
  ``wins + losses + breakeven = total``;
* ``gross_profit = sum(positive)``, ``gross_loss = sum(|negative|)``,
  ``total_realized = sum(all)``, all exact;
* ``win_rate_pct = wins / total * 100``, ``avg_realized = total_realized / total`` and
  ``profit_factor = gross_profit / gross_loss`` are rounded ROUND_HALF_UP (ties away from
  zero, the Paper_Engine ``_q`` rule) to two places; ``None`` when undefined;
* labels: win rate and average are "No closed trades" when ``total = 0`` (Req 3.6);
  profit factor is "No closed trades" when ``total = 0``, the ratio when
  ``gross_loss > 0``, "No losing trades" when ``gross_loss = 0`` and
  ``gross_profit > 0`` (Req 3.5), and an em dash when every closed trade broke even.

The arithmetic uses ``fractions.Fraction`` so the reference is exact at any scale (an
exact rational followed by one ROUND_HALF_UP step equals a ``Decimal`` quantize with
``ROUND_HALF_UP`` in an unbounded-precision context, without double rounding).

Requires Hypothesis, Playwright and a Chromium/Edge browser (``AQ_PLAYWRIGHT_CHANNEL``
selects the channel). Skipped when missing unless ``AQ_REQUIRE_BROWSER=1``.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from fractions import Fraction
from importlib.util import find_spec
import math
import os
from pathlib import Path
import re
import unittest

UI_JS = Path(__file__).resolve().parents[1] / "azworxquant" / "v6" / "terminal_assets" / "ui.js"
ORIGIN = "http://aq-metrics-p12.test"
DASH = "\u2014"
NO_CLOSED = "No closed trades"
NO_LOSING = "No losing trades"
MAX_EXPONENT = 400
REQUIRE = os.environ.get("AQ_REQUIRE_BROWSER") == "1"
HAVE_DEPS = find_spec("hypothesis") is not None and find_spec("playwright") is not None

if not HAVE_DEPS and REQUIRE:
    raise ImportError("hypothesis and playwright are required when AQ_REQUIRE_BROWSER=1")

# Whitespace removed by both JS String.prototype.trim and Python str.strip.
PADS = (" ", "\t", "\n", "\r", "\x0b", "\x0c", "\xa0", "\u2003", "\u3000")
LITERAL_ALPHABET = frozenset("0123456789+-.eE")
PLAIN_DECIMAL = re.compile(r"-?\d+(?:\.\d+)?", re.ASCII)
TWO_PLACES = re.compile(r"-?\d+\.\d{2}", re.ASCII)

METRICS_JS = """positions => {
  const isObj = v => v !== null && typeof v === 'object' && !Array.isArray(v);
  const build = v => (isObj(v) && '$aq' in v) ? (v.$aq === 'num' ? Number(v.v) : undefined) : v;
  const list = positions.map(p => (isObj(p) && 'realized_pnl' in p)
    ? Object.assign({}, p, {realized_pnl: build(p.realized_pnl)}) : p);
  const m = AQ.portfolio.metrics(list);
  return {m, frozen: Object.isFrozen(m) && Object.isFrozen(m.labels)};
}"""


def num_tag(value: float) -> dict:
    text = {"inf": "Infinity", "-inf": "-Infinity", "nan": "NaN"}.get(repr(value), repr(value))
    return {"$aq": "num", "v": text}


UNDEFINED = {"$aq": "undef"}


def exact_pnl(value) -> Fraction | None:
    """Reference parse of one ``realized_pnl`` (already rebuilt from its tag); None if invalid."""
    if isinstance(value, dict) and value.get("$aq") == "num":
        number = float(value["v"])
        return Fraction(Decimal(repr(number))) if math.isfinite(number) else None
    if not isinstance(value, str):
        return None  # None, booleans, lists, objects, undefined
    text = value.strip()
    if not text or not set(text) <= LITERAL_ALPHABET:
        return None
    try:
        parsed = Decimal(text)
    except InvalidOperation:
        return None
    if not parsed.is_finite():
        return None
    marker = max(text.rfind("e"), text.rfind("E"))
    if marker >= 0 and abs(int(text[marker + 1:])) > MAX_EXPONENT:
        return None
    return Fraction(parsed)


def half_up(value: Fraction) -> Fraction:
    """Round to two places, ties away from zero (ROUND_HALF_UP)."""
    scaled = abs(value) * 100
    whole = scaled.numerator // scaled.denominator
    if (scaled - whole) * 2 >= 1:
        whole += 1
    return Fraction(whole if value >= 0 else -whole, 100)


def reference_metrics(positions: list) -> dict:
    wins = losses = breakeven = unavailable = 0
    gross_profit = gross_loss = total_realized = Fraction(0)
    for position in positions:
        pnl = exact_pnl(position.get("realized_pnl", UNDEFINED)) if isinstance(position, dict) else None
        if pnl is None:
            unavailable += 1
            continue
        total_realized += pnl
        if pnl > 0:
            wins += 1
            gross_profit += pnl
        elif pnl < 0:
            losses += 1
            gross_loss += -pnl
        else:
            breakeven += 1
    total = wins + losses + breakeven
    return {
        "total": total, "wins": wins, "losses": losses, "breakeven": breakeven, "unavailable": unavailable,
        "gross_profit": gross_profit, "gross_loss": gross_loss, "total_realized": total_realized,
        "win_rate_pct": half_up(Fraction(wins * 100, total)) if total else None,
        "avg_realized": half_up(total_realized / total) if total else None,
        "profit_factor": half_up(gross_profit / gross_loss) if gross_loss > 0 else None,
    }


def as_fraction(text: str) -> Fraction:
    return Fraction(Decimal(text))


if HAVE_DEPS:
    from hypothesis import HealthCheck, given, settings, strategies as st

    pads = st.one_of(st.just(""), st.just(""), st.lists(st.sampled_from(PADS), min_size=1, max_size=2).map("".join))
    digits = st.text(alphabet="0123456789", max_size=18)

    @st.composite
    def exponent_part(draw):
        if draw(st.integers(min_value=0, max_value=2)):
            return ""
        value = draw(st.one_of(st.integers(min_value=-MAX_EXPONENT, max_value=MAX_EXPONENT),
                               st.sampled_from([MAX_EXPONENT, -MAX_EXPONENT, 0, 2, -8])))
        sign = "-" if value < 0 else draw(st.sampled_from(["", "+"]))
        return draw(st.sampled_from("eE")) + sign + draw(st.sampled_from(["", "", "00"])) + str(abs(value))

    @st.composite
    def decimal_literal(draw, sign_class: str):
        """A valid ASCII decimal literal whose value has the requested sign ('+', '-' or '0')."""
        # Shapes: 0 'int', 1 'int.', 2 'int.frac', 3 '.frac'.
        shape = draw(st.integers(min_value=0, max_value=3))
        whole = "" if shape == 3 else draw(digits)
        frac = draw(st.text(alphabet="0123456789", max_size=12)) if shape >= 2 else ""
        if sign_class == "0":
            whole, frac = "0" * len(whole), "0" * len(frac)
            sign = draw(st.sampled_from(["", "+", "-"]))
        else:
            nonzero = draw(st.sampled_from("123456789"))
            if shape < 2 or (shape == 2 and draw(st.booleans())):
                spot = draw(st.integers(min_value=0, max_value=len(whole)))
                whole = whole[:spot] + nonzero + whole[spot:]
            else:
                spot = draw(st.integers(min_value=0, max_value=len(frac)))
                frac = frac[:spot] + nonzero + frac[spot:]
            sign = "-" if sign_class == "-" else draw(st.sampled_from(["", "+"]))
        whole = whole if shape == 3 else (whole or "0")
        frac = frac if shape < 2 else (frac or "0")
        mantissa = {0: whole, 1: whole + ".", 2: whole + "." + frac, 3: "." + frac}[shape]
        return draw(pads) + sign + mantissa + draw(exponent_part()) + draw(pads)

    def money(sign_class: str):
        """Python ``str(Decimal)`` forms as the Paper_Engine emits them."""
        bounds = {"+": (Decimal("0.00000001"), Decimal("1000000")),
                  "-": (Decimal("-1000000"), Decimal("-0.00000001")),
                  "0": (Decimal(0), Decimal(0))}[sign_class]
        places2 = (Decimal("0.01"), Decimal("1000000")) if sign_class == "+" else \
            (Decimal("-1000000"), Decimal("-0.01")) if sign_class == "-" else bounds
        return st.one_of(
            st.decimals(min_value=places2[0], max_value=places2[1], places=2),
            st.decimals(min_value=bounds[0], max_value=bounds[1], places=8),
        ).map(str)

    def valid(sign_class: str):
        extra = [st.sampled_from(["0", "-0", "0.00", "0E-8", "-0.0e+5"])] if sign_class == "0" else []
        return st.one_of(decimal_literal(sign_class), decimal_literal(sign_class), money(sign_class), *extra)

    INVALID_VALUES = (None, "", "  ", "NaN", "nan", "Infinity", "-Infinity", "1,000", "1_000", "abc", "1e",
                      ".", "+", "-", "e5", "1.2.3", "0x10", "\u0661", "\uff11", "\u200b1", "1e401", "-2E-401",
                      "3e+999", "1e99999999999999999999", True, False, [], ["1"], {}, {"v": "1"})
    invalid = st.one_of(st.sampled_from(INVALID_VALUES), st.just(UNDEFINED),
                        st.sampled_from([float("nan"), float("inf"), float("-inf")]).map(num_tag))
    floats = st.floats(allow_nan=False, allow_infinity=False).map(num_tag)
    python_decimals = st.decimals(allow_nan=False, allow_infinity=False).map(str)  # any finite str(Decimal)

    MODES = {
        "mixed": st.one_of(valid("+"), valid("-"), valid("0"), floats, python_decimals, invalid),
        "no_losses": st.one_of(valid("+"), valid("+"), valid("0"), invalid),
        "breakeven": st.one_of(valid("0"), valid("0"), invalid),
        "invalid": invalid,
    }

    @st.composite
    def position(draw, values):
        kind = draw(st.integers(min_value=0, max_value=19))
        if kind == 0:
            return {"symbol": "XAUUSD"}  # realized_pnl missing
        if kind == 1:
            return draw(st.sampled_from([None, "5", 7, [{"realized_pnl": "1"}]]))  # not a plain record
        record = {"realized_pnl": draw(values)}
        if kind == 2:
            record.update(symbol="BTCUSDT", qty="0.5")
        return record

    @st.composite
    def closed_positions(draw):
        mode = draw(st.sampled_from(["mixed", "mixed", "mixed", "no_losses", "breakeven", "invalid", "empty"]))
        if mode == "empty":
            return []
        return draw(st.lists(position(MODES[mode]), max_size=20))


@unittest.skipUnless(HAVE_DEPS, "hypothesis/playwright not installed (set AQ_REQUIRE_BROWSER=1 to enforce)")
class PerformanceMetricsPropertyTests(unittest.TestCase):
    branches = {"no_closed": 0, "ratio": 0, "no_losing": 0, "dash": 0}
    ran = False

    @classmethod
    def setUpClass(cls) -> None:
        from playwright.sync_api import sync_playwright

        source = UI_JS.read_text(encoding="utf-8")
        cls._playwright = sync_playwright().start()
        channel = os.environ.get("AQ_PLAYWRIGHT_CHANNEL")
        try:
            cls._browser = cls._playwright.chromium.launch(**({"channel": channel} if channel else {}))
        except Exception:
            cls._playwright.stop()
            if REQUIRE:
                raise
            raise unittest.SkipTest("no Chromium/Edge browser available")
        cls.page = cls._browser.new_page()
        cls.page_errors: list[str] = []
        cls.page.on("pageerror", lambda exc: cls.page_errors.append(str(exc)))

        def handle(route):
            if route.request.url == ORIGIN + "/":
                route.fulfill(status=200, content_type="text/html",
                              body="<!doctype html><html><body><main id='main'></main></body></html>")
            else:
                route.fulfill(status=404, body="")

        cls.page.route(ORIGIN + "/**", handle)
        cls.page.goto(ORIGIN + "/")
        cls.page.add_script_tag(content=source)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._browser.close()
        cls._playwright.stop()

    def _metrics(self, positions: list) -> dict:
        result = self.page.evaluate(METRICS_JS, positions)
        self.assertTrue(result["frozen"])
        return result["m"]

    def _check(self, positions: list) -> str:
        """Assert Property 12 for one list; return the profit-factor branch exercised."""
        got = self._metrics(positions)
        ref = reference_metrics(positions)
        context = ascii(positions)

        # Partition: every position is counted exactly once.
        for key in ("total", "wins", "losses", "breakeven", "unavailable"):
            self.assertEqual(got[key], ref[key], f"{key}: {context}")
        self.assertEqual(got["wins"] + got["losses"] + got["breakeven"], got["total"], context)
        self.assertEqual(got["total"] + got["unavailable"], len(positions), context)

        # Exact sums as plain decimal strings.
        for key in ("gross_profit", "gross_loss", "total_realized"):
            self.assertIsInstance(got[key], str, context)
            self.assertRegex(got[key], PLAIN_DECIMAL.pattern + r"\Z", context)
            self.assertEqual(as_fraction(got[key]), ref[key], f"{key}: {context}")
        self.assertGreaterEqual(as_fraction(got["gross_profit"]), 0, context)
        self.assertGreaterEqual(as_fraction(got["gross_loss"]), 0, context)

        # Two-place ROUND_HALF_UP ratios, null when undefined.
        for key in ("win_rate_pct", "avg_realized", "profit_factor"):
            if ref[key] is None:
                self.assertIsNone(got[key], f"{key}: {context}")
            else:
                self.assertIsInstance(got[key], str, context)
                self.assertRegex(got[key], TWO_PLACES.pattern + r"\Z", context)
                self.assertEqual(as_fraction(got[key]), ref[key], f"{key}: {context}")

        labels = got["labels"]
        if ref["total"] == 0:  # Req 3.6
            self.assertEqual(labels, {"win_rate": NO_CLOSED, "profit_factor": NO_CLOSED,
                                      "avg_realized": NO_CLOSED}, context)
            return "no_closed"
        self.assertEqual(labels["win_rate"], got["win_rate_pct"] + "%", context)
        self.assertEqual(labels["avg_realized"], got["avg_realized"], context)
        if ref["gross_loss"] > 0:
            self.assertEqual(labels["profit_factor"], got["profit_factor"], context)
            return "ratio"
        if ref["gross_profit"] > 0:  # Req 3.5
            self.assertEqual(labels["profit_factor"], NO_LOSING, context)
            return "no_losing"
        self.assertEqual(labels["profit_factor"], DASH, context)  # every closed trade broke even
        return "dash"

    if HAVE_DEPS:
        @settings(max_examples=300, deadline=None, derandomize=True, database=None,
                  suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large])
        @given(positions=closed_positions())
        def test_1_metrics_partition_and_labels(self, positions: list) -> None:
            """**Validates: Requirements 3.5, 3.6, 13.3**"""
            type(self).ran = True
            type(self).branches[self._check(positions)] += 1
            self.assertEqual(self.page_errors, [])

    def test_2_every_label_branch_exercised(self) -> None:
        if not type(self).ran:
            self.skipTest("property test did not run in this process")
        for branch, count in self.branches.items():
            self.assertGreaterEqual(count, 10, self.branches)

    def test_3_examples(self) -> None:
        cases = [
            ([], "no_closed", {"total": 0}),
            ([{"realized_pnl": "10"}, {"realized_pnl": "-5"}, {"realized_pnl": "0"}], "ratio",
             {"profit_factor": "2.00", "win_rate_pct": "33.33", "avg_realized": "1.67"}),
            ([{"realized_pnl": "0.005"}], "no_losing", {"avg_realized": "0.01"}),  # half-up tie
            ([{"realized_pnl": "-0.005"}], "ratio", {"avg_realized": "-0.01", "profit_factor": "0.00"}),
            ([{"realized_pnl": "0E-8"}, {"realized_pnl": "-0"}], "dash", {"win_rate_pct": "0.00"}),
            ([{"realized_pnl": "NaN"}, {"realized_pnl": "1e401"}, None, {}], "no_closed", {"unavailable": 4}),
        ]
        for positions, branch, expected in cases:
            with self.subTest(positions=positions):
                self.assertEqual(self._check(positions), branch)
                got = self._metrics(positions)
                for key, value in expected.items():
                    self.assertEqual(got[key], value)


if __name__ == "__main__":
    unittest.main()
