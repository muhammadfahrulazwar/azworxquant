"""Property 1: provenance() label totality and faithfulness.

Feature: application-completion, Property 1: Provenance label totality and faithfulness
Validates: Requirements 3.2

Generated records (realistic backend payload strings mixed with junk and non-string
values, plus non-object records) are passed to the browser-side ``AQ.provenance`` in
``ui.js`` through ``page.evaluate``. Each result must be exactly one of the six
Provenance_Labels, equal an independent Python reference model of the documented
rules, and respect the model-independent invariants: ``synthetic: false`` never
yields SYNTHETIC, ``synthetic: true`` always yields SYNTHETIC unless the record is
explicitly unavailable, and SYNTHETIC only appears for a record indicating synthetic
origin.

Requires Hypothesis, Playwright and a Chromium/Edge browser (``AQ_PLAYWRIGHT_CHANNEL``
selects the channel). Skipped when missing unless ``AQ_REQUIRE_BROWSER=1``.
"""

from __future__ import annotations

from importlib.util import find_spec
import os
from pathlib import Path
import unittest

UI_JS = Path(__file__).resolve().parents[1] / "azworxquant" / "v6" / "terminal_assets" / "ui.js"
ORIGIN = "http://aq-ui.test"
LABELS = ("SYNTHETIC", "PAPER", "DEMO", "TESTNET", "READ-ONLY MARKET", "UNAVAILABLE")
REQUIRE = os.environ.get("AQ_REQUIRE_BROWSER") == "1"
HAVE_DEPS = find_spec("hypothesis") is not None and find_spec("playwright") is not None

if not HAVE_DEPS and REQUIRE:
    raise ImportError("hypothesis and playwright are required when AQ_REQUIRE_BROWSER=1")


def _lower(value: object) -> str:
    """Mirror of ui.js ``lower``: only strings are inspected, trimmed and lower-cased."""
    return value.strip().lower() if isinstance(value, str) else ""


def reference_provenance(record: object) -> str:
    """Independent Python model of the documented provenance() rules (first match wins)."""
    if not isinstance(record, dict):
        return "UNAVAILABLE"
    status, mode, scope, kind = (_lower(record.get(k)) for k in ("status", "mode", "scope", "kind"))
    source, tag = _lower(record.get("source")), _lower(record.get("provenance"))
    synthetic = record.get("synthetic")
    if status == "unavailable" or mode == "unavailable":
        return "UNAVAILABLE"
    if synthetic is True:
        return "SYNTHETIC"
    if "synthetic" in source or "synthetic" in tag:
        return "UNAVAILABLE" if synthetic is False else "SYNTHETIC"
    raw = record.get("provenance")
    if isinstance(raw, str) and raw in LABELS:
        return raw
    if "paper" in (scope, source, kind, mode):
        return "PAPER"
    tags = (source, tag)
    if mode == "demo" or any(t.startswith(("mt5:demo", "mt5-demo")) for t in tags):
        return "DEMO"
    if mode == "testnet" or any("testnet" in t for t in tags):
        return "TESTNET"
    if mode == "read-only" or scope == "market" or any(
            word in t for t in tags for word in ("ccxt", "binance", "mt5", "public-readonly")):
        return "READ-ONLY MARKET"
    return "UNAVAILABLE"


if HAVE_DEPS:
    from hypothesis import given, settings, strategies as st

    REALISTIC = (
        "synthetic-deterministic-fixture", "offline-synthetic-wave", "synthetic", "SYNTHETIC-fixture",
        "ccxt:binance:public-readonly", "ccxt:binance:testnet", "ccxt-public-ticker", "ccxt",
        "binance", "mt5:demo:MetaQuotes-Demo", "mt5:demo:Server", "mt5-demo-tick", "mt5", "mt5:live",
        "public-readonly", "paper", "demo", "testnet", "read-only", "market", "unavailable", "ok",
        "verified", "solana", "gateway", "none", "",
    )

    def _variants(word: str):
        """Case and surrounding-whitespace variants (ASCII whitespace only, where JS trim and
        Python strip agree)."""
        cased = st.sampled_from([word, word.lower(), word.upper(), word.title()])
        pad = st.sampled_from(["", " ", "  ", "\t", "\n", " \t"])
        return st.tuples(pad, cased, pad).map("".join)

    ascii_text = st.text(alphabet=st.characters(min_codepoint=0x20, max_codepoint=0x7e), max_size=24)
    strings = st.one_of(
        st.sampled_from(REALISTIC),
        st.sampled_from(REALISTIC).flatmap(_variants),
        st.sampled_from(LABELS),
        st.sampled_from(LABELS).flatmap(_variants),
        ascii_text,
        st.tuples(ascii_text, st.sampled_from(REALISTIC), ascii_text).map("".join),
    )
    scalars = st.one_of(
        st.none(), st.booleans(),
        st.integers(min_value=-(2 ** 53) + 1, max_value=2 ** 53 - 1),
        st.floats(allow_nan=False, allow_infinity=False),
    )
    leaf = st.one_of(scalars, strings)
    values = st.one_of(
        strings, scalars,
        st.lists(leaf, max_size=3),
        st.dictionaries(st.sampled_from(["source", "mode", "label", "x"]), leaf, max_size=3),
    )
    synthetic_values = st.one_of(st.just(True), st.just(False), scalars, strings)
    FIELDS = ("source", "provenance", "scope", "mode", "kind", "status", "connected")

    @st.composite
    def records(draw):
        record = {}
        if draw(st.booleans()):
            record["synthetic"] = draw(synthetic_values)
        for key in draw(st.lists(st.sampled_from(FIELDS), unique=True, max_size=len(FIELDS))):
            record[key] = draw(values)
        return record

    inputs = st.one_of(
        records(),
        st.one_of(st.none(), st.booleans(), st.integers(min_value=-10 ** 6, max_value=10 ** 6),
                  strings, st.lists(leaf, max_size=3)),
    )


@unittest.skipUnless(HAVE_DEPS, "hypothesis/playwright not installed (set AQ_REQUIRE_BROWSER=1 to enforce)")
class ProvenancePropertyTests(unittest.TestCase):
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

    def test_labels_match_reference_set(self) -> None:
        self.assertEqual(self.page.evaluate("[...AQ.PROVENANCE_LABELS]"), list(LABELS))

    if HAVE_DEPS:
        @settings(max_examples=200, deadline=None, derandomize=True, database=None)
        @given(record=inputs)
        def test_provenance_totality_and_faithfulness(self, record) -> None:
            label = self.page.evaluate("r => AQ.provenance(r)", record)
            self.assertIn(label, LABELS, record)
            self.assertEqual(label, reference_provenance(record), record)
            if isinstance(record, dict):
                synthetic = record.get("synthetic")
                unavailable = "unavailable" in (_lower(record.get("status")), _lower(record.get("mode")))
                if synthetic is False:
                    self.assertNotEqual(label, "SYNTHETIC", record)
                if synthetic is True and not unavailable:
                    self.assertEqual(label, "SYNTHETIC", record)
                if label == "SYNTHETIC":
                    origin = (synthetic is True or "synthetic" in _lower(record.get("source"))
                              or "synthetic" in _lower(record.get("provenance")))
                    self.assertTrue(origin, record)
            else:
                self.assertEqual(label, "UNAVAILABLE", record)
            self.assertEqual(self.page_errors, [])


if __name__ == "__main__":
    unittest.main()
