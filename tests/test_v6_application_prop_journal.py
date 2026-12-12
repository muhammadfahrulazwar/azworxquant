"""Property 13: journal filter soundness and completeness.

Feature: application-completion, Property 13: Journal filter soundness and completeness
Validates: Requirements 13.4

Generated journal row sets and filter selections (symbol/side/status/source) are passed to
the browser-side ``AQ.portfolio.filterJournal`` in ``ui.js`` through ``page.evaluate``.
Every returned row must match all active filters (soundness), every input row matching all
active filters must be returned (completeness), and the output must be ordered by time
descending. The independent Python reference model follows the documented rules: a filter
is active when its value is neither null nor ''; matching is exact string equality and a
missing/null row field never matches; rows whose time does not parse sort last; equal
instants keep their input order.

Row times are generated only in ECMAScript Date Time String Format (``...Z`` or ``+HH:MM``
offsets, with or without milliseconds), whose parse result is fixed by the language spec,
plus clearly unparseable tokens. The expected instant of each row is computed in Python
when the string is generated, so the model never relies on the browser's ``Date.parse``.

Requires Hypothesis, Playwright and a Chromium/Edge browser (``AQ_PLAYWRIGHT_CHANNEL``
selects the channel). Skipped when missing unless ``AQ_REQUIRE_BROWSER=1``.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from importlib.util import find_spec
import math
import os
from pathlib import Path
import unittest

UI_JS = Path(__file__).resolve().parents[1] / "azworxquant" / "v6" / "terminal_assets" / "ui.js"
ORIGIN = "http://aq-ui.test"
FILTERS = ("symbol", "side", "status", "source")
SOURCES = {"order": "Paper order", "decision": "Runner decision"}
REQUIRE = os.environ.get("AQ_REQUIRE_BROWSER") == "1"
HAVE_DEPS = find_spec("hypothesis") is not None and find_spec("playwright") is not None

if not HAVE_DEPS and REQUIRE:
    raise ImportError("hypothesis and playwright are required when AQ_REQUIRE_BROWSER=1")

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
# Field value pools: realistic values plus case/whitespace near-misses that exact
# string equality must keep apart.
POOLS = {
    "symbol": ("BTC/USDT", "ETH/USDT", "XAU/USD", "btc/usdt", " BTC/USDT", "BTCUSDT"),
    "side": ("BUY", "SELL", "HOLD", "buy", "BUY "),
    "status": ("FILLED", "REJECTED", "PENDING_APPROVAL", "SKIPPED", "filled"),
    "source": (SOURCES["order"], SOURCES["decision"], "paper order", "Paper  order"),
}
UNPARSEABLE = ("", "not-a-time", "pending", "\u2014", "n/a")


def format_time(ms: int, style: str, offset_minutes: int) -> tuple[str, int]:
    """Render instant ``ms`` in an ECMAScript Date Time String Format and return the string
    with the instant it denotes (seconds-only styles truncate the milliseconds)."""
    if style.startswith("s_"):
        ms -= ms % 1000
    if style.endswith("_z"):
        offset_minutes = 0
    instant = EPOCH + timedelta(milliseconds=ms)
    local = instant + timedelta(minutes=offset_minutes)
    text = local.strftime("%Y-%m-%dT%H:%M:%S")
    if style.startswith("ms"):
        text += f".{ms % 1000:03d}"
    if style in ("ms_z", "s_z"):
        return text + "Z", ms
    sign = "+" if offset_minutes >= 0 else "-"
    hours, minutes = divmod(abs(offset_minutes), 60)
    return f"{text}{sign}{hours:02d}:{minutes:02d}", ms


def reference_filter(rows: list[dict], instants: list[int | None], filters: dict) -> list[str]:
    """Independent model of filterJournal: returns the expected row ids in output order."""
    active = [(k, filters[k]) for k in FILTERS if k in filters and filters[k] not in (None, "")]
    matched = [
        (row, instant) for row, instant in zip(rows, instants)
        if all(row.get(k) is not None and row[k] == v for k, v in active)
    ]
    # Python's sort is stable, so equal instants (including all unparseable rows) keep
    # their input order; unparseable times sort after every parseable one.
    matched.sort(key=lambda pair: math.inf if pair[1] is None else -pair[1])
    return [row["id"] for row, _ in matched]


def matches_all(row: dict, filters: dict) -> bool:
    return all(row.get(k) is not None and row[k] == filters[k]
               for k in FILTERS if filters.get(k) not in (None, ""))


if HAVE_DEPS:
    from hypothesis import given, settings, strategies as st

    MIN_MS, MAX_MS = 0, 4_102_444_799_999  # 1970-01-01 .. 2099-12-31 UTC
    offsets = st.sampled_from([0, 60, -60, 330, -300, 420, 840, -720, 545])
    styles = st.sampled_from(["ms_z", "s_z", "ms_off", "s_off"])

    @st.composite
    def journals(draw):
        # A small pool of instants so that ties (same instant, possibly written in
        # different formats or offsets) are common.
        pool = draw(st.lists(st.integers(min_value=MIN_MS, max_value=MAX_MS), min_size=1, max_size=4))
        count = draw(st.integers(min_value=0, max_value=12))
        rows, instants = [], []
        for index in range(count):
            row: dict = {"id": f"r{index}"}
            if draw(st.integers(min_value=0, max_value=5)) == 0:
                kind = draw(st.sampled_from(["missing", "null", "token"]))
                if kind == "null":
                    row["time"] = None
                elif kind == "token":
                    row["time"] = draw(st.sampled_from(UNPARSEABLE))
                instants.append(None)
            else:
                text, ms = format_time(draw(st.sampled_from(pool)), draw(styles), draw(offsets))
                row["time"] = text
                instants.append(ms)
            for key in FILTERS:
                choice = draw(st.integers(min_value=0, max_value=9))
                if choice == 0:
                    continue  # field absent
                row[key] = None if choice == 1 else "" if choice == 2 else draw(st.sampled_from(POOLS[key]))
            rows.append(row)
        filters: dict = {}
        for key in FILTERS:
            choice = draw(st.integers(min_value=0, max_value=5))
            if choice == 0:
                continue  # key absent: inactive
            filters[key] = None if choice == 1 else "" if choice == 2 else draw(st.sampled_from(POOLS[key]))
        return rows, instants, filters


FILTER_JS = """([rows, filters]) => {
  const before = JSON.stringify(rows);
  const out = AQ.portfolio.filterJournal(rows, filters);
  return {
    isArray: Array.isArray(out),
    fresh: out !== rows,
    ids: out.map(r => r.id),
    identity: out.every(r => rows.includes(r)),
    pure: JSON.stringify(rows) === before,
  };
}"""


@unittest.skipUnless(HAVE_DEPS, "hypothesis/playwright not installed (set AQ_REQUIRE_BROWSER=1 to enforce)")
class JournalFilterPropertyTests(unittest.TestCase):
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

    def test_filter_keys_and_sources_match_reference(self) -> None:
        self.assertEqual(self.page.evaluate("[...AQ.portfolio.JOURNAL_FILTERS]"), list(FILTERS))
        self.assertEqual(self.page.evaluate("({...AQ.portfolio.JOURNAL_SOURCES})"), SOURCES)

    if HAVE_DEPS:
        @settings(max_examples=300, deadline=None, derandomize=True, database=None)
        @given(case=journals())
        def test_journal_filter_soundness_completeness_and_order(self, case) -> None:
            """**Validates: Requirements 13.4**"""
            rows, instants, filters = case
            result = self.page.evaluate(FILTER_JS, [rows, filters])
            context = {"rows": rows, "filters": filters, "ids": result["ids"]}
            self.assertTrue(result["isArray"], context)
            self.assertTrue(result["fresh"], context)
            self.assertTrue(result["identity"], context)
            self.assertTrue(result["pure"], context)

            by_id = {row["id"]: (row, instant) for row, instant in zip(rows, instants)}
            ids = result["ids"]
            self.assertEqual(len(ids), len(set(ids)), context)
            # Soundness: every returned row matches all active filters.
            for row_id in ids:
                self.assertTrue(matches_all(by_id[row_id][0], filters), context)
            # Completeness: every matching row is returned.
            expected_set = {row["id"] for row in rows if matches_all(row, filters)}
            self.assertEqual(set(ids), expected_set, context)
            # Order: time descending, unparseable last, ties in input order.
            keys = [math.inf if by_id[i][1] is None else -by_id[i][1] for i in ids]
            self.assertEqual(keys, sorted(keys), context)
            self.assertEqual(ids, reference_filter(rows, instants, filters), context)
            self.assertEqual(self.page_errors, [])


if __name__ == "__main__":
    unittest.main()
