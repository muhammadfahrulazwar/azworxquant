"""Property 15: the Preference_Store loader normalizes arbitrary localStorage contents.

Feature: application-completion, Property 15: Preference loader normalizes arbitrary storage
Validates: Requirements 17.3

ui.js is loaded into a page on a routed fake origin (which gives the page a real
localStorage). Hypothesis generates raw ``aq.prefs`` strings in Python; each
example writes the raw value into localStorage, calls ``AQ.loadPrefs()`` (and
``AQ.savePrefs()`` for the save property) and compares the result with an
independent Python oracle.
"""

from __future__ import annotations

import importlib
from importlib.util import find_spec
import json
import os
from pathlib import Path
import unittest

UI_JS = Path(__file__).resolve().parents[1] / "azworxquant" / "v6" / "terminal_assets" / "ui.js"
ORIGIN = "http://aq-prefs.test"
HAVE_HYPOTHESIS = find_spec("hypothesis") is not None
KEYS = ["timezone", "density", "autoRefresh"]
DEFAULTS = {"timezone": "UTC", "density": "comfortable", "autoRefresh": True}
ALLOWED = {"timezone": ("UTC", "Asia/Jakarta", "local"), "density": ("comfortable", "compact")}


def _skip_or_fail(reason: str) -> None:
    if os.environ.get("AQ_REQUIRE_BROWSER") == "1":
        raise AssertionError(reason)
    raise unittest.SkipTest(f"{reason} (set AQ_REQUIRE_BROWSER=1 to enforce)")


def _reject_constant(token: str):
    # JS JSON.parse rejects NaN / Infinity / -Infinity; Python json accepts them by default.
    raise ValueError(f"non-JSON constant {token}")


def parse_like_js(raw):
    """Python model of ``JSON.parse`` acceptance; returns (ok, value)."""
    if raw is None:
        return False, None
    try:
        return True, json.loads(raw, parse_constant=_reject_constant)
    except ValueError:
        return False, None


def valid_entries(value) -> dict:
    """Own, allowed preference entries of a parsed JSON value (oracle)."""
    if not isinstance(value, dict):
        return {}
    out = {}
    for key in KEYS:
        if key not in value:
            continue
        item = value[key]
        if key == "autoRefresh":
            if type(item) is bool:
                out[key] = item
        elif type(item) is str and item in ALLOWED[key]:
            out[key] = item
    return out


def oracle_load(raw) -> dict:
    ok, value = parse_like_js(raw)
    merged = dict(DEFAULTS)
    if ok:
        merged.update(valid_entries(value))
    return merged


if HAVE_HYPOTHESIS:
    from hypothesis import given, settings, strategies as st

    NEAR_MISS = st.sampled_from([
        "utc", "Utc", " UTC", "UTC ", "Asia/jakarta", "asia/jakarta", "Asia/Tokyo", "Local", "LOCAL",
        "Compact", "COMFORTABLE", "dense", "", "true", "false", "True", 1, 0, -1, 1.5, None,
        [], ["UTC"], {}, {"value": "UTC"}, True, False,
    ])
    ALLOWED_VALUE = st.sampled_from(["UTC", "Asia/Jakarta", "local", "comfortable", "compact", True, False])
    JSON_SCALAR = st.one_of(
        st.none(), st.booleans(), st.integers(min_value=-(10 ** 20), max_value=10 ** 20),
        st.floats(allow_nan=False, allow_infinity=False), st.text(max_size=12))
    JSON_VALUE = st.recursive(
        JSON_SCALAR,
        lambda children: st.one_of(st.lists(children, max_size=3),
                                   st.dictionaries(st.text(max_size=6), children, max_size=3)),
        max_leaves=6)
    UNKNOWN_KEY = st.one_of(
        st.sampled_from(["__proto__", "constructor", "prototype", "apiKey", "secret", "token",
                         "hasOwnProperty", "toString", "Timezone", "auto_refresh", "polluted"]),
        st.text(max_size=8))
    POLLUTION = st.sampled_from([
        {"polluted": 1}, {"density": "compact", "polluted": True}, {"timezone": "local"}, {"autoRefresh": False}])

    @st.composite
    def object_raw(draw) -> str:
        """JSON object text built from raw pairs so duplicate keys (last wins) can occur."""
        pairs = []
        for key in KEYS:
            if draw(st.booleans()):
                pairs.append((key, draw(st.one_of(ALLOWED_VALUE, NEAR_MISS, JSON_VALUE))))
        for _ in range(draw(st.integers(min_value=0, max_value=3))):
            key = draw(UNKNOWN_KEY)
            value = draw(POLLUTION) if key in ("__proto__", "constructor", "prototype") else draw(JSON_VALUE)
            pairs.append((key, value))
        if pairs and draw(st.booleans()):
            # Duplicate one key with a new value; JSON.parse and json.loads both keep the last.
            key = draw(st.sampled_from([k for k, _ in pairs]))
            pairs.append((key, draw(st.one_of(ALLOWED_VALUE, NEAR_MISS))))
        pairs = draw(st.permutations(pairs))
        body = "{" + ",".join(f"{json.dumps(k)}:{json.dumps(v)}" for k, v in pairs) + "}"
        pad = st.text(alphabet=" \t\n\r", max_size=3)
        return draw(pad) + body + draw(pad)

    NON_OBJECT_RAW = st.one_of(JSON_SCALAR, st.lists(JSON_VALUE, max_size=3)).map(json.dumps)
    INVALID_RAW = st.one_of(
        st.text(alphabet=st.characters(blacklist_categories=("Cs",)), max_size=40),
        st.sampled_from(["NaN", "Infinity", "-Infinity", '{"autoRefresh": NaN}', "{'density': 'compact'}",
                         '{"density": "compact",}', "\u00a0{}", "\ufeff{}", "undefined", "{", "}"]),
        object_raw().map(lambda s: s.rstrip()[:-1]),  # truncated object: missing closing brace
    )
    STORAGE_RAW = st.one_of(object_raw(), NON_OBJECT_RAW, INVALID_RAW, st.none())
    PARTIAL_JSON = st.one_of(object_raw(), NON_OBJECT_RAW)

    PROPERTY_SETTINGS = settings(max_examples=200, deadline=None, derandomize=True, database=None)


LOAD_SCRIPT = """raw => {
    localStorage.clear();
    const protoBefore = Object.getOwnPropertyNames(Object.prototype).sort().join(',');
    if (raw === null) localStorage.removeItem('aq.prefs'); else localStorage.setItem('aq.prefs', raw);
    const prefs = AQ.loadPrefs();
    const out = {json: JSON.stringify(prefs), keys: Object.keys(prefs), frozen: Object.isFrozen(prefs),
                 proto: Object.getPrototypeOf(prefs) === Object.prototype,
                 clean: protoBefore === Object.getOwnPropertyNames(Object.prototype).sort().join(',')
                        && ({}).polluted === undefined,
                 stored: localStorage.getItem('aq.prefs')};
    localStorage.clear();
    return out;
}"""

SAVE_SCRIPT = """([raw, partialJson]) => {
    localStorage.clear();
    const protoBefore = Object.getOwnPropertyNames(Object.prototype).sort().join(',');
    if (raw === null) localStorage.removeItem('aq.prefs'); else localStorage.setItem('aq.prefs', raw);
    const partial = JSON.parse(partialJson);
    const prefs = AQ.savePrefs(partial);
    const stored = localStorage.getItem('aq.prefs');
    const out = {json: JSON.stringify(prefs), keys: Object.keys(prefs), frozen: Object.isFrozen(prefs),
                 stored, storageKeys: Object.keys(localStorage),
                 density: document.documentElement.dataset.density,
                 clean: protoBefore === Object.getOwnPropertyNames(Object.prototype).sort().join(',')
                        && ({}).polluted === undefined};
    localStorage.clear();
    AQ.applyPrefs(null);
    return out;
}"""


@unittest.skipUnless(HAVE_HYPOTHESIS or os.environ.get("AQ_REQUIRE_BROWSER") == "1",
                     "hypothesis not installed (set AQ_REQUIRE_BROWSER=1 to enforce)")
class PreferenceLoaderPropertyTests(unittest.TestCase):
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

    def test_oracle_examples(self) -> None:
        """Sanity check of the Python oracle against hand-picked inputs."""
        self.assertEqual(oracle_load(None), DEFAULTS)
        self.assertEqual(oracle_load("NaN"), DEFAULTS)
        self.assertEqual(oracle_load('{"autoRefresh": false, "autoRefresh": 1}'), DEFAULTS)
        self.assertEqual(oracle_load('{"density": "compact", "__proto__": {"timezone": "local"}}'),
                         {"timezone": "UTC", "density": "compact", "autoRefresh": True})

    if HAVE_HYPOTHESIS:
        @PROPERTY_SETTINGS
        @given(raw=STORAGE_RAW)
        def test_load_prefs_normalizes_arbitrary_storage(self, raw) -> None:
            """Feature: application-completion, Property 15: Preference loader normalizes arbitrary storage

            **Validates: Requirements 17.3**
            """
            result = self.page.evaluate(LOAD_SCRIPT, raw)
            self.assertEqual(result["keys"], KEYS)
            self.assertEqual(json.loads(result["json"]), oracle_load(raw))
            self.assertTrue(result["frozen"])
            self.assertTrue(result["proto"])
            self.assertTrue(result["clean"], "Object.prototype was modified")
            self.assertEqual(result["stored"], raw, "loadPrefs must not rewrite storage")

        @PROPERTY_SETTINGS
        @given(raw=STORAGE_RAW, partial=PARTIAL_JSON)
        def test_save_prefs_writes_only_normalized_preferences(self, raw, partial) -> None:
            """Feature: application-completion, Property 15: Preference loader normalizes arbitrary storage

            **Validates: Requirements 17.3**
            """
            expected = oracle_load(raw)
            expected.update(valid_entries(json.loads(partial)))
            result = self.page.evaluate(SAVE_SCRIPT, [raw, partial])
            self.assertEqual(result["keys"], KEYS)
            self.assertEqual(json.loads(result["json"]), expected)
            self.assertTrue(result["frozen"])
            self.assertEqual(result["storageKeys"], ["aq.prefs"])
            stored = json.loads(result["stored"])
            self.assertEqual(list(stored), KEYS)
            self.assertEqual(stored, expected)
            self.assertEqual(result["density"], expected["density"])
            self.assertTrue(result["clean"], "Object.prototype was modified")


if __name__ == "__main__":
    unittest.main()
