"""Property 2: the missing-value formatter ``AQ.fmt()`` never fabricates a value.

Feature: application-completion, Property 2: Missing-value formatter never fabricates
Validates: Requirements 3.3

``ui.js`` is loaded into a routed fake origin (as in ``test_v6_application_ui_static.py``)
and driven through ``page.evaluate``. JSON cannot carry ``undefined``, ``NaN`` or
``Infinity``, so every input travels as a tagged value ``{kind, v}`` that the page
rebuilds before calling ``AQ.fmt(value)`` or ``AQ.fmt(value, {digits})``. Finite numbers
travel as Python ``repr`` strings and are rebuilt with ``Number()``, which is exact for
shortest round-trip representations (including ``-0.0``).

Reference model (``ui.js`` ``fmt`` semantics):

* ``undefined`` / ``null`` / ``''`` / non-finite number -> ``'—'``;
* finite number -> ``toLocaleString('en-US', {maximumFractionDigits: d})`` where ``d`` is
  ``digits`` when it is an integer in 0..20, else 4. ICU rounds the shortest decimal
  representation half away from zero, strips trailing fractional zeros, groups the
  integer part with commas, never uses an exponent, and keeps the sign of negative
  values even when they round to zero (``-0.00001`` -> ``'-0'``, ``-0`` -> ``'-0'``);
* boolean -> ``'Yes'`` / ``'No'``;
* string -> returned unchanged (whitespace-only strings and the literal ``'—'`` included);
* anything else -> ``String(value)``.

The helpers ``AQ.money`` and ``AQ.signed`` are checked for the same "never fabricate"
rule on absent inputs, and ``AQ.money`` must keep every fractional digit of a plain
decimal string (padding to two places, never rounding).

The browser is Chromium, or the channel named by ``AQ_PLAYWRIGHT_CHANNEL``. Missing
Hypothesis, Playwright or a browser skips the class unless ``AQ_REQUIRE_BROWSER=1``.
"""

from __future__ import annotations

import math
import os
import re
import unittest
from decimal import ROUND_HALF_UP, Decimal, localcontext
from importlib.util import find_spec
from pathlib import Path

UI_JS = Path(__file__).resolve().parents[1] / "azworxquant" / "v6" / "terminal_assets" / "ui.js"
ORIGIN = "http://aq-fmt-p2.test"
DASH = "\u2014"
REQUIRE = os.environ.get("AQ_REQUIRE_BROWSER") == "1"
HAVE_DEPS = find_spec("hypothesis") is not None and find_spec("playwright") is not None

ABSENT_KINDS = ("undefined", "null", "empty", "nan", "inf", "-inf")
NO_DIGITS = object()  # sentinel: call fmt(value) without an options object

BUILD_JS = """
const build = t => {
  switch (t.kind) {
    case 'undefined': return undefined;
    case 'null': return null;
    case 'empty': return '';
    case 'nan': return NaN;
    case 'inf': return Infinity;
    case '-inf': return -Infinity;
    case 'number': return Number(t.v);
    case 'string': return t.v;
    case 'bool': return t.v;
    case 'bigint': return BigInt(t.v);
    case 'array': return t.v.slice();
    case 'object': return Object.assign({}, t.v);
  }
  throw new Error('unknown kind ' + t.kind);
};
"""

FMT_JS = "([t, hasDigits, digits]) => {" + BUILD_JS + """
  const value = build(t);
  const out = hasDigits ? AQ.fmt(value, {digits}) : AQ.fmt(value);
  return {type: typeof out, out: String(out), negZero: Object.is(value, -0)};
}"""

ABSENT_HELPERS_JS = "([t, currency]) => {" + BUILD_JS + """
  const value = build(t);
  const money = currency === null ? AQ.money(value) : AQ.money(value, {currency});
  const signed = AQ.signed(value);
  return {moneyType: typeof money, money: String(money), signedType: typeof signed, signed: String(signed)};
}"""

MONEY_JS = """([text, currency]) => {
  const out = currency === null ? AQ.money(text) : AQ.money(text, {currency});
  return {type: typeof out, out: String(out)};
}"""

NUMBER_SHAPE = re.compile(r"-?\d{1,3}(?:,\d{3})*(?:\.\d*[1-9])?")


def effective_digits(digits) -> int:
    """ui.js: ``Number.isInteger(raw) && 0 <= raw <= 20 ? raw : 4`` (booleans are not integers)."""
    return digits if type(digits) is int and 0 <= digits <= 20 else 4


def group(digits: str) -> str:
    """Comma-group an ASCII digit string from the right (the ``\\B(?=(\\d{3})+(?!\\d))`` regex)."""
    head = len(digits) % 3 or 3
    parts = [digits[:head]] + [digits[i:i + 3] for i in range(head, len(digits), 3)]
    return ",".join(parts)


def reference_number(x: float, digits: int) -> str:
    """en-US ``toLocaleString`` with ``maximumFractionDigits=digits`` on the shortest repr."""
    exact = Decimal(repr(x))
    with localcontext() as ctx:
        ctx.prec = 2000
        rounded = abs(exact).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)
    whole, _, fraction = format(rounded, "f").partition(".")
    fraction = fraction.rstrip("0")
    body = group(whole) + ("." + fraction if fraction else "")
    return ("-" if math.copysign(1.0, x) < 0 else "") + body


def reference_money(text: str, currency) -> str:
    """ui.js ``money`` on a plain decimal string: group, pad fraction to two, never round."""
    match = re.fullmatch(r"([+-]?)(\d+)(?:\.(\d+))?", text.strip())
    assert match is not None, text
    sign, whole, fraction = match.group(1), match.group(2), match.group(3) or ""
    amount = f"{group(whole)}.{fraction.ljust(2, '0')}"
    code = (currency or "USD").upper()
    body = f"${amount}" if code == "USD" else f"{amount} {code}"
    return ("-" if sign == "-" else "") + body


if HAVE_DEPS:
    from hypothesis import given, settings, strategies as st

    SETTINGS = settings(max_examples=200, deadline=None, derandomize=True, database=None)

    finite_floats = st.one_of(
        st.floats(allow_nan=False, allow_infinity=False),
        st.integers(min_value=-(2 ** 53), max_value=2 ** 53).map(float),
        # Short decimals hit rounding halves such as 1.005 and 0.00005.
        st.decimals(min_value=-10 ** 6, max_value=10 ** 6, places=6,
                    allow_nan=False, allow_infinity=False).map(float),
        st.sampled_from([0.0, -0.0, -0.00001, 0.5, -0.5, 2.5, 1.005, 5e-324, -5e-324,
                         1e21, 1.7976931348623157e308, 123456789.123456789]),
    )
    plain_decimal_strings = (
        st.decimals(allow_nan=False, allow_infinity=False, places=None)
        .filter(lambda d: abs(d.adjusted()) < 400 and abs(d.as_tuple().exponent) < 400)
        .map(lambda d: format(d, "f"))
    )
    strings = st.one_of(
        st.text(),
        plain_decimal_strings,
        st.sampled_from([" ", "  \t", DASH, "0", "0.10000", "-1E+5", "1_000", "2650.123456789",
                         "NaN", "Infinity", "undefined", "null", "\u00a0", "\u00dcn\u00efc\u00f8d\u00e9 \u2713",
                         "\U0001f4c8 XAU/USD"]),
    )
    absent = st.sampled_from(ABSENT_KINDS).map(lambda kind: {"kind": kind, "v": None})
    present = st.one_of(
        finite_floats.map(lambda x: {"kind": "number", "v": repr(x), "x": x}),
        strings.filter(lambda s: s != "").map(lambda s: {"kind": "string", "v": s}),
        st.booleans().map(lambda b: {"kind": "bool", "v": b}),
        st.integers(min_value=-(10 ** 30), max_value=10 ** 30).map(lambda n: {"kind": "bigint", "v": str(n)}),
        st.lists(st.integers(min_value=-1000, max_value=1000), max_size=5).map(
            lambda xs: {"kind": "array", "v": xs}),
        st.dictionaries(st.sampled_from(["a", "b", "price"]), st.integers(0, 9), max_size=3).map(
            lambda d: {"kind": "object", "v": d}),
    )
    tagged_values = st.one_of(absent, present)
    digit_options = st.one_of(
        st.just(NO_DIGITS),
        st.integers(min_value=0, max_value=6),
        st.sampled_from([-1, 21, 2.5, "2", None, True]),
    )
    currencies = st.sampled_from([None, "USD", "usd", "usdt", "IDR"])

    class FmtNeverFabricatesPropertyTests(unittest.TestCase):
        """Property 2 against the real ``ui.js`` runtime in one shared browser page."""

        @classmethod
        def setUpClass(cls) -> None:
            from playwright.sync_api import sync_playwright

            channel = os.environ.get("AQ_PLAYWRIGHT_CHANNEL")
            options = {"channel": channel} if channel else {}
            cls._playwright = sync_playwright().start()
            try:
                cls._browser = cls._playwright.chromium.launch(**options)
            except Exception:
                cls._playwright.stop()
                if REQUIRE:
                    raise
                raise unittest.SkipTest("no Chromium/Edge browser available")
            cls.page_errors: list[str] = []
            cls.page = cls._browser.new_page()
            cls.page.on("pageerror", lambda exc: cls.page_errors.append(str(exc)))
            cls.page.route(ORIGIN + "/**", lambda route: route.fulfill(
                status=200, content_type="text/html", body="<!doctype html><html><body></body></html>"))
            cls.page.goto(ORIGIN + "/")
            cls.page.add_script_tag(content=UI_JS.read_text(encoding="utf-8"))

        @classmethod
        def tearDownClass(cls) -> None:
            cls._browser.close()
            cls._playwright.stop()

        def tearDown(self) -> None:
            self.assertEqual(self.page_errors, [])

        @SETTINGS
        @given(tagged=tagged_values, digits=digit_options)
        def test_fmt_dash_exactly_for_absent_and_otherwise_derived_from_input(self, tagged, digits) -> None:
            has_digits = digits is not NO_DIGITS
            result = self.page.evaluate(FMT_JS, [{k: tagged[k] for k in ("kind", "v")}, has_digits,
                                                 digits if has_digits else None])
            self.assertEqual(result["type"], "string")
            out, kind, value = result["out"], tagged["kind"], tagged["v"]
            is_absent = kind in ABSENT_KINDS
            # '—' exactly for absent / non-finite input (or a string that literally is '—').
            self.assertEqual(out == DASH, is_absent or (kind == "string" and value == DASH), (tagged, out))
            if is_absent:
                self.assertIsNone(re.search(r"\d", out), "absent input produced a digit")
                return
            if kind == "string":
                self.assertEqual(out, value)  # never reformatted or re-rounded
            elif kind == "bool":
                self.assertEqual(out, "Yes" if value else "No")
            elif kind == "bigint":
                self.assertEqual(out, value)
            elif kind == "array":
                self.assertEqual(out, ",".join(str(n) for n in value))
            elif kind == "object":
                self.assertEqual(out, "[object Object]")
            else:
                x = tagged["x"]
                places = effective_digits(digits if has_digits else None)
                self.assertEqual(result["negZero"], x == 0 and math.copysign(1.0, x) < 0)
                # Structure: en-US grouping, no exponent, no trailing fractional zeros.
                self.assertIsNotNone(NUMBER_SHAPE.fullmatch(out), (x, places, out))
                fraction = out.partition(".")[2]
                self.assertLessEqual(len(fraction), places)
                # Sign preserved, including values that round to zero.
                self.assertEqual(out.startswith("-"), math.copysign(1.0, x) < 0, (x, out))
                # Value: within half a unit of the last kept place of the shortest repr.
                parsed = Decimal(out.replace(",", ""))
                with localcontext() as ctx:
                    ctx.prec = 2000
                    error = abs(parsed - Decimal(repr(x)))
                self.assertLessEqual(error, Decimal(5).scaleb(-places - 1), (x, places, out))
                self.assertEqual(out, reference_number(x, places))

        @SETTINGS
        @given(kind=st.sampled_from(ABSENT_KINDS), currency=currencies)
        def test_money_and_signed_never_fabricate_for_absent_input(self, kind, currency) -> None:
            result = self.page.evaluate(ABSENT_HELPERS_JS, [{"kind": kind, "v": None}, currency])
            self.assertEqual((result["moneyType"], result["signedType"]), ("string", "string"))
            self.assertEqual(result["money"], DASH, kind)
            self.assertEqual(result["signed"], DASH, kind)

        @SETTINGS
        @given(text=plain_decimal_strings, currency=currencies)
        def test_money_keeps_every_fractional_digit(self, text, currency) -> None:
            result = self.page.evaluate(MONEY_JS, [text, currency])
            self.assertEqual(result["type"], "string")
            out = result["out"]
            fraction = text.partition(".")[2]
            kept = out.partition(".")[2].split(" ")[0]
            self.assertEqual(kept, fraction.ljust(2, "0"), (text, out))  # never rounded or truncated
            self.assertEqual(out, reference_money(text, currency))

else:

    class FmtNeverFabricatesPropertyTests(unittest.TestCase):
        def test_dependencies_available(self) -> None:
            if REQUIRE:
                raise AssertionError("hypothesis and playwright are required (AQ_REQUIRE_BROWSER=1)")
            self.skipTest("optional hypothesis/playwright dependencies unavailable")


if __name__ == "__main__":
    unittest.main()
