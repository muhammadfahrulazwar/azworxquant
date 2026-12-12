"""Property 7: the client decimal gate matches the engine.

Feature: application-completion, Property 7: Client decimal gate matches the engine
Validates: Requirements 7.5

Generated strings are passed to the browser-side ``AQ.isPositiveDecimal`` and
``AQ.validTicketNumber`` in ``ui.js`` through ``page.evaluate``. The oracle is the real
Paper_Engine acceptance rule: Python ``Decimal(s)`` succeeds, is finite and is ``> 0``.
``validTicketNumber`` additionally enforces the backend field bound of 1..32 characters
(Python ``len``, i.e. code points).

The generator concentrates on the interesting regions of the ``Decimal`` string grammar
(surrounding Unicode whitespace and lookalikes, signs, underscores anywhere, Unicode
decimal digits, exponents at the libmpdec EMAX/ETINY and ssize_t boundaries, special
values, zeros and near-miss mutations) plus a share of arbitrary text. Lone surrogates
are excluded because they cannot cross the JSON bridge into the page.

Requires Hypothesis, Playwright and a Chromium/Edge browser (``AQ_PLAYWRIGHT_CHANNEL``
selects the channel). Skipped when missing unless ``AQ_REQUIRE_BROWSER=1``.
"""

from __future__ import annotations

from decimal import Decimal
from importlib.util import find_spec
import os
from pathlib import Path
import unittest

UI_JS = Path(__file__).resolve().parents[1] / "azworxquant" / "v6" / "terminal_assets" / "ui.js"
ORIGIN = "http://aq-ui.test"
REQUIRE = os.environ.get("AQ_REQUIRE_BROWSER") == "1"
HAVE_DEPS = find_spec("hypothesis") is not None and find_spec("playwright") is not None

if not HAVE_DEPS and REQUIRE:
    raise ImportError("hypothesis and playwright are required when AQ_REQUIRE_BROWSER=1")


def engine_accepts(text: str) -> bool:
    """The Paper_Engine rule: ``Decimal(text)`` parses, is finite and is strictly positive."""
    try:
        value = Decimal(text)
        return value.is_finite() and value > 0
    except (ArithmeticError, ValueError, TypeError):  # decimal.InvalidOperation is an ArithmeticError
        return False


def ticket_accepts(text: str) -> bool:
    return 1 <= len(text) <= 32 and engine_accepts(text)


if HAVE_DEPS:
    from hypothesis import given, settings, strategies as st

    # Python str.isspace() characters (stripped by Decimal) and non-whitespace lookalikes.
    PY_WHITESPACE = (" ", "\t", "\n", "\r", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x1f", "\x85",
                     "\xa0", "\u1680", "\u2000", "\u2003", "\u200a", "\u2028", "\u2029", "\u202f",
                     "\u205f", "\u3000")
    LOOKALIKES = ("\u200b", "\ufeff", "\u180e", "\u2060", "\x00")
    pads = st.one_of(
        st.just(""), st.just(""),
        st.lists(st.sampled_from(PY_WHITESPACE), min_size=1, max_size=3).map("".join),
        st.sampled_from(LOOKALIKES),
    )

    unicode_digit = st.characters(categories=["Nd"])
    digit_char = st.one_of(
        st.sampled_from("0123456789"), st.sampled_from("0123456789"), st.sampled_from("0123456789"),
        unicode_digit,
    )

    @st.composite
    def digit_runs(draw, min_size=0, max_size=8):
        chars = draw(st.lists(st.one_of(digit_char, st.just("0")), min_size=min_size, max_size=max_size))
        for _ in range(draw(st.integers(min_value=0, max_value=2))):  # underscores anywhere
            chars.insert(draw(st.integers(min_value=0, max_value=len(chars))), draw(st.sampled_from(["_", "__"])))
        return "".join(chars)

    # Exponent anchors: libmpdec MAX context EMAX / ETINY, the internal infinity
    # exponent, ssize_t clamping bounds, and small ordinary exponents.
    EXP_ANCHORS = (0, 5, -5, 999999999999999999, 1000000000000000000, -1999999999999999997,
                   -1999999999999999998, -999999999999999999, 2000000000000000001,
                   2 ** 63 - 1, 2 ** 63, -(2 ** 63), -(2 ** 63) - 1, 10 ** 30, -(10 ** 30))

    @st.composite
    def exponents(draw):
        marker = draw(st.sampled_from(["e", "E"]))
        choice = draw(st.integers(min_value=0, max_value=3))
        if choice == 0:  # malformed exponent digits
            return marker + draw(st.sampled_from(["", "+", "-", "_", "e5", ".5", " 5"]))
        value = draw(st.sampled_from(EXP_ANCHORS)) + draw(st.integers(min_value=-12, max_value=12))
        sign = "-" if value < 0 else draw(st.sampled_from(["", "+"]))
        body = draw(st.sampled_from(["", "", "0", "000"])) + str(abs(value))
        if draw(st.booleans()):
            position = draw(st.integers(min_value=0, max_value=len(body)))
            body = body[:position] + "_" + body[position:]
        return marker + sign + body

    @st.composite
    def numeric_literals(draw):
        sign = draw(st.sampled_from(["", "", "+", "-"]))
        shape = draw(st.integers(min_value=0, max_value=4))
        if shape == 0:  # int
            mantissa = draw(digit_runs(min_size=1))
        elif shape == 1:  # int.frac
            mantissa = draw(digit_runs(min_size=1)) + "." + draw(digit_runs(min_size=1))
        elif shape == 2:  # int.
            mantissa = draw(digit_runs(min_size=1)) + "."
        elif shape == 3:  # .frac
            mantissa = "." + draw(digit_runs(min_size=1))
        else:  # possibly empty runs: '.', '', '_', '._'
            mantissa = draw(digit_runs()) + draw(st.sampled_from(["", "."])) + draw(digit_runs())
        exponent = draw(st.one_of(st.just(""), st.just(""), exponents()))
        return draw(pads) + sign + mantissa + exponent + draw(pads)

    SPECIALS = ("inf", "Inf", "INF", "infinity", "Infinity", "-inf", "+Infinity", "-Infinity", "Infinit",
                "nan", "NaN", "-nan", "+NaN", "NaN123", "NaN_1", "nan(1)", "sNaN", "-sNaN", "sNaN5", "snan",
                "NaNe5", "infe5", "Infinityy")
    specials = st.tuples(pads, st.sampled_from(SPECIALS), pads).map("".join)

    ZEROS = ("0", "-0", "+0", "0.0", "0.000", ".0", "0.", "0e5", "0E-5", "-0e999999999999999999",
             "_0_", "0_0", "00", "0e1000000000000000000", "0.0e-1999999999999999997")
    zeros = st.tuples(pads, st.sampled_from(ZEROS), pads).map("".join)

    NEAR_MISS = ("_", " ", ".", "e", "E", "+", "-", ",", "\x00", "\u200b", "x", "\u00b2", "\uff11", "\u0663")

    @st.composite
    def mutated(draw):
        text = draw(numeric_literals())
        position = draw(st.integers(min_value=0, max_value=len(text)))
        return text[:position] + draw(st.sampled_from(NEAR_MISS)) + text[position:]

    arbitrary = st.text(alphabet=st.characters(blacklist_categories=["Cs"]), max_size=40)
    ascii_noise = st.text(alphabet=st.sampled_from("0123456789._eE+- "), max_size=12)

    candidates = st.one_of(
        numeric_literals(), numeric_literals(), numeric_literals(), numeric_literals(),
        specials, zeros, mutated(), mutated(), ascii_noise, arbitrary,
    )


@unittest.skipUnless(HAVE_DEPS, "hypothesis/playwright not installed (set AQ_REQUIRE_BROWSER=1 to enforce)")
class DecimalGatePropertyTests(unittest.TestCase):
    outcomes = {True: 0, False: 0}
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

    def _gate(self, text: str) -> list[bool]:
        return self.page.evaluate("s => [AQ.isPositiveDecimal(s), AQ.validTicketNumber(s)]", text)

    if HAVE_DEPS:
        @settings(max_examples=200, deadline=None, derandomize=True, database=None)
        @given(text=candidates)
        def test_1_gate_matches_engine(self, text: str) -> None:
            type(self).ran = True
            expected = engine_accepts(text)
            type(self).outcomes[expected] += 1
            accepted, ticket = self._gate(text)
            self.assertEqual(accepted, expected, ascii(text))
            self.assertEqual(ticket, ticket_accepts(text), ascii(text))
            self.assertEqual(self.page_errors, [])

    def test_2_both_outcomes_exercised(self) -> None:
        if not type(self).ran:
            self.skipTest("property test did not run in this process")
        self.assertGreaterEqual(self.outcomes[True], 20, self.outcomes)
        self.assertGreaterEqual(self.outcomes[False], 20, self.outcomes)

    def test_3_non_strings_rejected(self) -> None:
        self.assertEqual(self.page.evaluate(
            "[1, 0.5, null, undefined, true, ['1'], {}].map(v => [AQ.isPositiveDecimal(v),"
            " AQ.validTicketNumber(v)])"), [[False, False]] * 7)


if __name__ == "__main__":
    unittest.main()
