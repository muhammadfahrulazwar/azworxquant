"""Property 14: the journal CSV export round trips through a standard CSV reader.

Feature: application-completion, Property 14: CSV export round trips
Validates: Requirements 13.7

ui.js is loaded into a page on a routed fake origin (as in the other property tests).
Hypothesis generates header strings and rectangular row sets of arbitrary text cells in
Python, including commas, double quotes, CR, LF, CRLF, unicode, empty strings and
single-column tables. Each example calls ``AQ.portfolio.toCsv(columns, rows)`` through
``page.evaluate`` and parses the returned text with Python's ``csv.reader`` over
``io.StringIO(text, newline='')`` so CR characters inside quoted fields are preserved.
The parsed records must equal ``[columns] + rows`` exactly.

A second property drives the displayed-journal path: ``setDisplayedJournal(rows)`` then
``toCsv(displayed.columns, displayed.rows)`` must parse back to the journal header plus
the displayed rows.

Alphabet restriction: ``page.evaluate`` transfers arguments and results as JSON-like
values, which cannot carry lone UTF-16 surrogates, so generated text excludes the
Unicode surrogate category (Cs). Every other code point, including NUL and other
control characters, may appear.
"""

from __future__ import annotations

import csv
import importlib
from importlib.util import find_spec
import io
import os
from pathlib import Path
import unittest

UI_JS = Path(__file__).resolve().parents[1] / "azworxquant" / "v6" / "terminal_assets" / "ui.js"
ORIGIN = "http://aq-csv.test"
HAVE_HYPOTHESIS = find_spec("hypothesis") is not None
JOURNAL_COLUMNS = ["Time", "Source", "Symbol", "Side", "Status", "Quantity", "Price", "Fee",
                   "Strategy", "Detail"]


def _skip_or_fail(reason: str) -> None:
    if os.environ.get("AQ_REQUIRE_BROWSER") == "1":
        raise AssertionError(reason)
    raise unittest.SkipTest(f"{reason} (set AQ_REQUIRE_BROWSER=1 to enforce)")


def parse_csv(text: str) -> list[list[str]]:
    """Standard-library CSV reader; newline='' keeps CR inside quoted fields intact."""
    return list(csv.reader(io.StringIO(text, newline=""), strict=True))


if HAVE_HYPOTHESIS:
    from hypothesis import given, settings, strategies as st

    # Lone surrogates (category Cs) cannot cross the page.evaluate JSON boundary.
    PIECE = st.one_of(
        st.sampled_from([",", '"', '""', "\r", "\n", "\r\n", " ", "\t", "=", "\u00e9", "\u20ac",
                         "\U0001f600", "\u0000"]),
        st.characters(blacklist_categories=("Cs",)),
    )
    CELL = st.lists(PIECE, max_size=6).map("".join)

    @st.composite
    def tables(draw, width=None, header=None):
        """(columns, rows) with every row as wide as the header (displayed tables are rectangular)."""
        width = width or draw(st.integers(min_value=1, max_value=6))
        columns = header if header is not None else draw(st.lists(CELL, min_size=width, max_size=width))
        rows = draw(st.lists(st.lists(CELL, min_size=width, max_size=width), max_size=8))
        return columns, rows

    PROPERTY_SETTINGS = settings(max_examples=200, deadline=None, derandomize=True, database=None)


TO_CSV_SCRIPT = "([columns, rows]) => AQ.portfolio.toCsv(columns, rows)"

DISPLAYED_SCRIPT = """rows => {
    const shown = AQ.portfolio.setDisplayedJournal(rows);
    const same = AQ.portfolio.displayedJournal() === shown;
    const out = {columns: [...shown.columns], rows: shown.rows.map(r => [...r]), same,
                 csv: AQ.portfolio.toCsv(shown.columns, shown.rows)};
    AQ.portfolio.setDisplayedJournal([]);
    return out;
}"""


@unittest.skipUnless(HAVE_HYPOTHESIS or os.environ.get("AQ_REQUIRE_BROWSER") == "1",
                     "hypothesis not installed (set AQ_REQUIRE_BROWSER=1 to enforce)")
class CsvExportRoundTripPropertyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not HAVE_HYPOTHESIS:
            _skip_or_fail("hypothesis not installed")
        try:
            sync_playwright = importlib.import_module("playwright.sync_api").sync_playwright
        except ImportError:
            _skip_or_fail("playwright not installed")
        channel = os.environ.get("AQ_PLAYWRIGHT_CHANNEL")
        cls._pw = sync_playwright().start()
        try:
            cls.browser = cls._pw.chromium.launch(**({"channel": channel} if channel else {}))
        except Exception as exc:  # pragma: no cover - environment dependent
            cls._pw.stop()
            _skip_or_fail(f"no Chromium/Edge browser available: {exc}")
        cls.page = cls.browser.new_page()
        cls.errors: list[str] = []
        cls.page.on("pageerror", lambda exc: cls.errors.append(str(exc)))

        def handle(route):
            if route.request.url == ORIGIN + "/":
                route.fulfill(status=200, content_type="text/html",
                              body="<!doctype html><html><body><main id='main'></main></body></html>")
            else:
                route.fulfill(status=404, body="")

        cls.page.route(ORIGIN + "/**", handle)
        cls.page.goto(ORIGIN + "/")
        cls.page.add_script_tag(content=UI_JS.read_text(encoding="utf-8"))
        cls.page.wait_for_function("typeof window.AQ === 'object'")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.browser.close()
        cls._pw.stop()

    def tearDown(self) -> None:
        self.assertEqual(self.errors, [])

    def _to_csv(self, columns, rows) -> str:
        return self.page.evaluate(TO_CSV_SCRIPT, [columns, rows])

    def test_examples(self) -> None:
        """Hand-picked records: quoting, CRLF terminators, the single-empty-field record, null."""
        self.assertEqual(self._to_csv(["a", "b"], [["1,2", 'say "hi"'], ["x\r\ny", ""]]),
                         'a,b\r\n"1,2","say ""hi"""\r\n"x\r\ny",\r\n')
        self.assertEqual(self._to_csv([""], [[""], [None]]), '""\r\n""\r\n""\r\n')
        self.assertEqual(parse_csv(self._to_csv([""], [[""], [None]])), [[""], [""], [""]])
        self.assertEqual(self._to_csv(["=SUM(A1)"], [["+1"]]), "=SUM(A1)\r\n+1\r\n")

    if HAVE_HYPOTHESIS:
        @PROPERTY_SETTINGS
        @given(table=tables())
        def test_to_csv_round_trips_through_csv_reader(self, table) -> None:
            """Feature: application-completion, Property 14: CSV export round trips

            **Validates: Requirements 13.7**
            """
            columns, rows = table
            text = self._to_csv(columns, rows)
            self.assertTrue(text.endswith("\r\n"), repr(text))
            self.assertEqual(parse_csv(text), [columns] + rows, repr(text))

        @PROPERTY_SETTINGS
        @given(table=tables(width=len(JOURNAL_COLUMNS), header=JOURNAL_COLUMNS))
        def test_displayed_journal_export_round_trips(self, table) -> None:
            """Feature: application-completion, Property 14: CSV export round trips

            **Validates: Requirements 13.7**
            """
            _, rows = table
            result = self.page.evaluate(DISPLAYED_SCRIPT, rows)
            self.assertTrue(result["same"])
            self.assertEqual(result["columns"], JOURNAL_COLUMNS)
            self.assertEqual(result["rows"], rows)
            self.assertEqual(parse_csv(result["csv"]), [JOURNAL_COLUMNS] + result["rows"], repr(result["csv"]))


if __name__ == "__main__":
    unittest.main()
