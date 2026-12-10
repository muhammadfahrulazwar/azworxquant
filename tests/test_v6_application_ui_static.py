"""Static and browser smoke checks for the Design_System runtime ``ui.js``.

The static part needs no dependencies. The browser part runs when Playwright and
a Chromium/Edge browser are available (``AQ_PLAYWRIGHT_CHANNEL`` selects the
channel) and is mandatory when ``AQ_REQUIRE_BROWSER=1``.
"""

from __future__ import annotations

import importlib
import json
import os
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "azworxquant" / "v6" / "terminal_assets"
UI_JS = ASSETS / "ui.js"
FRONT_END_ASSETS = ("ui.js", "terminal.js", "trading_ui.js", "index.html")
ORIGIN = "http://aq-ui.test"

# CSP is script-src 'self': no HTML string injection, dynamic code, or inline handlers in any asset.
FORBIDDEN_PATTERNS = {
    "innerHTML": re.compile(r"\binnerHTML\b"),
    "outerHTML": re.compile(r"\bouterHTML\b"),
    "insertAdjacentHTML": re.compile(r"\binsertAdjacentHTML\b"),
    "eval(": re.compile(r"(?<![\w$.])eval\s*\("),
    "new Function(": re.compile(r"\bnew\s+Function\s*\("),
    "document.write": re.compile(r"\bdocument\s*\.\s*write(?:ln)?\b"),
    "string timer": re.compile(r"\bset(?:Timeout|Interval)\s*\(\s*[\"'`]"),
}
INLINE_HANDLER = re.compile(r"\bon[a-z]+\s*=\s*[\"']", re.I)
SET_HANDLER_ATTRIBUTE = re.compile(r"setAttribute(?:NS)?\s*\(\s*(?:[^,()]+,\s*)?[\"'`]on", re.I)


class _MarkupAudit(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.scripts: list[dict] = []
        self.handlers: list[tuple[str, str]] = []
        self.styles: list[tuple[str, str]] = []
        self.urls: list[tuple[str, str, str]] = []
        self.style_blocks = 0
        self._script: dict | None = None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        for name, value in attrs:
            if name.startswith("on"):
                self.handlers.append((tag, name))
            if name == "style":
                self.styles.append((tag, value or ""))
            if name in {"src", "href", "action", "formaction"}:
                self.urls.append((tag, name, value or ""))
        if tag == "script":
            self._script = {"src": values.get("src"), "content": ""}
            self.scripts.append(self._script)
        elif tag == "style":
            self.style_blocks += 1

    def handle_endtag(self, tag):
        if tag == "script":
            self._script = None

    def handle_data(self, data):
        if self._script is not None:
            self._script["content"] += data


class FrontEndAssetStaticTests(unittest.TestCase):
    def setUp(self) -> None:
        self.sources = {name: (ASSETS / name).read_text(encoding="utf-8") for name in FRONT_END_ASSETS}

    def test_no_html_injection_or_dynamic_code(self) -> None:
        for name, source in self.sources.items():
            for label, pattern in FORBIDDEN_PATTERNS.items():
                with self.subTest(asset=name, pattern=label):
                    self.assertIsNone(pattern.search(source), f"{label} in {name}")

    def test_no_inline_event_handler_attributes(self) -> None:
        for name, source in self.sources.items():
            with self.subTest(asset=name):
                self.assertIsNone(INLINE_HANDLER.search(source), name)
                self.assertIsNone(SET_HANDLER_ATTRIBUTE.search(source), name)

    def test_index_markup_is_csp_clean(self) -> None:
        audit = _MarkupAudit()
        audit.feed(self.sources["index.html"])
        audit.close()
        self.assertEqual([s["src"] for s in audit.scripts],
                         ["/assets/charts.js", "/assets/ui.js", "/assets/terminal.js", "/assets/trading_ui.js"])
        for script in audit.scripts:
            self.assertEqual(script["content"].strip(), "", f"inline script content in {script['src']}")
        self.assertEqual(audit.handlers, [])
        # style-src allows 'unsafe-inline', but the shell keeps all styling in terminal.css.
        self.assertEqual(audit.styles, [])
        self.assertEqual(audit.style_blocks, 0)
        for tag, attribute, value in audit.urls:
            with self.subTest(tag=tag, attribute=attribute, value=value):
                self.assertRegex(value, r"^(/(?!/)|#)", "only same-origin paths and fragments")


class UiStaticTests(unittest.TestCase):
    def setUp(self) -> None:
        self.source = UI_JS.read_text(encoding="utf-8")

    def test_exports_single_frozen_namespace(self) -> None:
        self.assertIn("Object.defineProperty(window, 'AQ'", self.source)
        self.assertIn("Object.freeze({", self.source)
        # Wrapped in an IIFE so terminal.js top-level helpers are not redeclared.
        self.assertIn("(function () {", self.source)
        self.assertTrue(self.source.rstrip().endswith("})();"))
        for top_level in ("\nfunction el(", "\nfunction button(", "\nfunction table(", "\nfunction api(",
                          "\nasync function api(", "\nconst el ", "\nlet el "):
            self.assertNotIn(top_level, self.source)

    def test_error_table_covers_terminal_codes(self) -> None:
        terminal = (UI_JS.parent / "terminal.js").read_text(encoding="utf-8")
        block = re.search(r"const errors = \{(.*?)\n\};", terminal, re.S)
        self.assertIsNotNone(block)
        codes = re.findall(r"^\s*([a-z_]+):", block.group(1), re.M)
        self.assertTrue(codes)
        table = re.search(r"const ERROR_MESSAGES = Object\.freeze\(\{(.*?)\n  \}\);", self.source, re.S)
        self.assertIsNotNone(table)
        for code in codes + ["runner_busy", "risk_limit_out_of_bounds", "unsupported_candle_request",
                             "candles_unavailable", "operation_failed"]:
            self.assertRegex(table.group(1), rf"\n\s*{code}:", code)

    def test_post_requests_carry_local_headers(self) -> None:
        self.assertIn("'Content-Type': 'application/json', 'X-AQ-Local': '1'", self.source)
        self.assertIn("credentials: 'same-origin'", self.source)


class UiBrowserTests(unittest.TestCase):
    def test_runtime_behaviour_in_browser(self) -> None:
        require = os.environ.get("AQ_REQUIRE_BROWSER") == "1"
        try:
            sync_playwright = importlib.import_module("playwright.sync_api").sync_playwright
        except ImportError:
            if require:
                raise
            self.skipTest("playwright not installed (set AQ_REQUIRE_BROWSER=1 to enforce)")
        channel = os.environ.get("AQ_PLAYWRIGHT_CHANNEL")
        options = {"channel": channel} if channel else {}
        source = UI_JS.read_text(encoding="utf-8")
        posts: list[dict] = []

        def handle(route):
            request = route.request
            path = request.url[len(ORIGIN):]
            if path == "/":
                route.fulfill(status=200, content_type="text/html",
                              body="<!doctype html><html><body><button id='opener'>Open</button>"
                                   "<main id='main'></main></body></html>")
            elif path == "/api/v1/health":
                route.fulfill(status=200, content_type="application/json", body='{"status":"ok"}')
            elif path == "/api/trading/mode":
                posts.append({"method": request.method, "headers": request.headers,
                              "body": request.post_data})
                route.fulfill(status=400, content_type="application/json",
                              body='{"error":"invalid_mode","message":"bad"}')
            elif path == "/api/v1/broken":
                route.fulfill(status=200, content_type="text/plain", body="not json")
            else:
                route.fulfill(status=404, body="")

        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(**options)
            except Exception:
                if require:
                    raise
                self.skipTest("no Chromium/Edge browser available")
            try:
                page = browser.new_page()
                errors: list[str] = []
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                page.route(ORIGIN + "/**", handle)
                page.goto(ORIGIN + "/")
                page.add_script_tag(content=source)

                svg = page.evaluate("""() => {
                    const s = AQ.icon('trading');
                    const l = AQ.icon('stop', {label: 'Emergency'});
                    const f = AQ.icon('does-not-exist');
                    return {tag: s.tagName, ns: s.namespaceURI, hidden: s.getAttribute('aria-hidden'),
                            focusable: s.getAttribute('focusable'), stroke: s.getAttribute('stroke'),
                            labelRole: l.getAttribute('role'), label: l.getAttribute('aria-label'),
                            labelHidden: l.getAttribute('aria-hidden'), fallback: f.getAttribute('class'),
                            frozen: Object.isFrozen(AQ)};
                }""")
                self.assertEqual(svg["tag"], "svg")
                self.assertEqual(svg["ns"], "http://www.w3.org/2000/svg")
                self.assertEqual(svg["hidden"], "true")
                self.assertEqual(svg["focusable"], "false")
                self.assertEqual(svg["stroke"], "currentColor")
                self.assertEqual((svg["labelRole"], svg["label"], svg["labelHidden"]), ("img", "Emergency", None))
                self.assertEqual(svg["fallback"], "icon icon-fallback")
                self.assertTrue(svg["frozen"])

                safety = page.evaluate("""() => {
                    let rejected = false;
                    try { AQ.el('div', {attrs: {onclick: 'x()'}}); } catch (e) { rejected = true; }
                    let jsUrl = false;
                    try { AQ.el('a', {attrs: {href: 'javascript:alert(1)'}}); } catch (e) { jsUrl = true; }
                    const t = AQ.table(document.body, ['A'], [['<b>x</b>'], [null]], {label: 'Sample'});
                    const wrap = t.parentElement;
                    return {rejected, jsUrl, bold: t.querySelector('b') !== null,
                            cell: t.tBodies[0].rows[0].cells[0].textContent,
                            missing: t.tBodies[0].rows[1].cells[0].textContent,
                            role: wrap.getAttribute('role'), tab: wrap.tabIndex, name: wrap.getAttribute('aria-label'),
                            prov: AQ.provenanceBadge('READ-ONLY MARKET').className,
                            provText: AQ.provenanceBadge('bogus').textContent};
                }""")
                self.assertTrue(safety["rejected"])
                self.assertTrue(safety["jsUrl"])
                self.assertFalse(safety["bold"])
                self.assertEqual(safety["cell"], "<b>x</b>")
                self.assertEqual(safety["missing"], "—")
                self.assertEqual((safety["role"], safety["tab"], safety["name"]), ("region", 0, "Sample"))
                self.assertEqual(safety["prov"], "badge prov prov-market")
                self.assertEqual(safety["provText"], "UNAVAILABLE")

                # Dialog: default focus Cancel, focus trap, Escape -> false, focus returns.
                page.focus("#opener")
                page.evaluate("""() => { window.__result = 'pending';
                    AQ.dialog({title: 'Emergency Stop', body: 'Stop everything?', confirmLabel: 'Stop',
                               danger: true}).then(v => { window.__result = v; }); }""")
                self.assertEqual(page.evaluate("document.activeElement.textContent"), "Cancel")
                self.assertEqual(page.evaluate("document.querySelector('.dialog').getAttribute('aria-modal')"), "true")
                page.keyboard.press("Tab")
                self.assertEqual(page.evaluate("document.activeElement.textContent"), "Stop")
                page.keyboard.press("Tab")
                self.assertEqual(page.evaluate("document.activeElement.textContent"), "Cancel")
                page.keyboard.press("Shift+Tab")
                self.assertEqual(page.evaluate("document.activeElement.textContent"), "Stop")
                page.keyboard.press("Escape")
                page.wait_for_function("window.__result !== 'pending'")
                self.assertIs(page.evaluate("window.__result"), False)
                self.assertEqual(page.evaluate("document.activeElement.id"), "opener")
                self.assertIsNone(page.query_selector(".dialog-backdrop"))

                # Toast: polite live region, no focus change, auto-dismiss.
                toast = page.evaluate("""() => {
                    const before = document.activeElement.id;
                    AQ.toast('Saved', {timeout: 200});
                    const region = document.querySelector('.toast-region');
                    return {live: region.getAttribute('aria-live'), role: region.getAttribute('role'),
                            text: region.textContent, focus: document.activeElement.id === before};
                }""")
                self.assertEqual((toast["live"], toast["role"], toast["text"]), ("polite", "status", "Saved"))
                self.assertTrue(toast["focus"])
                page.wait_for_function("document.querySelector('.toast-region').childElementCount === 0")

                # panelState: busy flag, error with code and Retry calling the read thunk.
                state = page.evaluate("""async () => {
                    const p = AQ.panel(document.querySelector('#main'), 'Quotes', {provenance: 'PAPER'});
                    AQ.panelState(p, 'loading');
                    const busy = p.getAttribute('aria-busy');
                    let retried = 0;
                    AQ.panelState(p, 'error', {message: 'Quotes could not load.', code: 'candles_unavailable',
                                               retry: () => { retried += 1; }});
                    const block = p.body.querySelector('.state-block');
                    block.querySelector('button').click();
                    await new Promise(r => setTimeout(r, 0));
                    const errorBusy = p.getAttribute('aria-busy');
                    AQ.panelState(p, 'disconnected', {message: 'MT5 not connected'});
                    const link = p.body.querySelector('a');
                    return {busy, errorBusy, retried, cls: block.className, role: block.getAttribute('role'),
                            code: block.querySelector('.state-code').textContent,
                            href: link.getAttribute('href'), linkText: link.textContent};
                }""")
                self.assertEqual(state["busy"], "true")
                self.assertEqual(state["errorBusy"], "false")
                self.assertEqual(state["retried"], 1)
                self.assertEqual(state["cls"], "state-block state-error")
                self.assertEqual(state["role"], "alert")
                self.assertEqual(state["code"], "Code: candles_unavailable")
                self.assertEqual((state["href"], state["linkText"]), ("#connections", "Open Connections"))

                # Segmented radiogroup with roving tabindex and arrow keys.
                page.evaluate("""() => {
                    window.__mode = null;
                    const s = AQ.segmented([['manual', 'Manual', 'Record only'], ['semi-auto', 'Semi-auto', 'Approve'],
                                            ['autonomous', 'Autonomous', 'Fill']], 'manual',
                                           v => { window.__mode = v; }, {label: 'Operating mode'});
                    document.querySelector('#main').append(s);
                }""")
                page.focus(".segmented-option[aria-checked='true']")
                page.keyboard.press("ArrowRight")
                seg = page.evaluate("""() => ({mode: window.__mode,
                    checked: [...document.querySelectorAll('.segmented-option')].map(b => b.getAttribute('aria-checked')),
                    tabs: [...document.querySelectorAll('.segmented-option')].map(b => b.tabIndex),
                    group: document.querySelector('.segmented').getAttribute('role'),
                    desc: document.querySelector('.segmented-description').textContent})""")
                self.assertEqual(seg["mode"], "semi-auto")
                self.assertEqual(seg["checked"], ["false", "true", "false"])
                self.assertEqual(seg["tabs"], [-1, 0, -1])
                self.assertEqual(seg["group"], "radiogroup")
                self.assertEqual(seg["desc"], "Approve")

                # api(): GET prefix, POST headers, error mapping, non-JSON, busy().
                result = page.evaluate("""async () => {
                    const health = await AQ.api('/health');
                    let postError = null;
                    const control = document.createElement('button');
                    document.body.append(control);
                    let disabledDuring = null;
                    try {
                        await AQ.busy(control, () => { disabledDuring = control.disabled;
                            return AQ.api('/api/trading/mode', {mode: 'manual'}); });
                    } catch (e) { postError = {message: e.message, detail: e.detail, status: e.status}; }
                    let broken = null;
                    try { await AQ.api('/broken'); } catch (e) { broken = e.message; }
                    let bad = null;
                    try { await AQ.api('//evil.test/x'); } catch (e) { bad = e.message; }
                    const alertNode = AQ.alertNear(control, 'Mode change failed.');
                    return {health, postError, broken, bad, disabledDuring, disabledAfter: control.disabled,
                            alertRole: alertNode.getAttribute('role'),
                            adjacent: control.nextElementSibling === alertNode,
                            described: control.getAttribute('aria-describedby') === alertNode.id};
                }""")
                self.assertEqual(result["health"], {"status": "ok"})
                self.assertEqual(result["postError"], {"message": "invalid_mode", "detail": "bad", "status": 400})
                self.assertEqual(result["broken"], "operation_failed")
                self.assertEqual(result["bad"], "invalid_api_path")
                self.assertTrue(result["disabledDuring"])
                self.assertFalse(result["disabledAfter"])
                self.assertEqual(result["alertRole"], "alert")
                self.assertTrue(result["adjacent"])
                self.assertTrue(result["described"])
                self.assertEqual(len(posts), 1)
                self.assertEqual(posts[0]["method"], "POST")
                self.assertEqual(posts[0]["headers"].get("x-aq-local"), "1")
                self.assertEqual(posts[0]["headers"].get("content-type"), "application/json")
                self.assertEqual(json.loads(posts[0]["body"]), {"mode": "manual"})

                # provenance(): labels derived from real backend payload shapes.
                records = [
                    ({"source": "synthetic-deterministic-fixture", "provenance": "offline-synthetic-wave",
                      "synthetic": True}, "SYNTHETIC"),
                    ({"source": "ccxt:binance:public-readonly", "provenance": "ccxt-public-ticker",
                      "synthetic": False}, "READ-ONLY MARKET"),
                    ({"source": "ccxt:binance:testnet", "provenance": "ccxt-public-ticker",
                      "synthetic": False}, "TESTNET"),
                    ({"source": "mt5:demo:MetaQuotes-Demo", "provenance": "mt5-demo-tick",
                      "synthetic": False}, "DEMO"),
                    ({"kind": "paper", "mode": "paper", "connected": True}, "PAPER"),
                    ({"kind": "mt5", "mode": "demo", "connected": True}, "DEMO"),
                    ({"kind": "ccxt", "mode": "unavailable", "connected": False}, "UNAVAILABLE"),
                    ({"kind": "solana", "mode": "read-only", "connected": True}, "READ-ONLY MARKET"),
                    ({"provenance": "SYNTHETIC", "bars": []}, "SYNTHETIC"),
                    ({"provenance": "READ-ONLY MARKET"}, "READ-ONLY MARKET"),
                    ({"symbol": "BTC/USDT", "status": "unavailable", "error": "quote_unavailable"}, "UNAVAILABLE"),
                    ({"source": "synthetic-fixture", "synthetic": False}, "UNAVAILABLE"),
                    ({"provenance": "SYNTHETIC", "synthetic": False}, "UNAVAILABLE"),
                    ({"scope": "paper"}, "PAPER"),
                    ({}, "UNAVAILABLE"),
                    (None, "UNAVAILABLE"),
                    ([1], "UNAVAILABLE"),
                ]
                labels = page.evaluate("rs => rs.map(r => AQ.provenance(r))", [r for r, _ in records])
                self.assertEqual(labels, [label for _, label in records])
                self.assertEqual(page.evaluate("[...AQ.PROVENANCE_LABELS]"),
                                 ["SYNTHETIC", "PAPER", "DEMO", "TESTNET", "READ-ONLY MARKET", "UNAVAILABLE"])
                self.assertTrue(page.evaluate("Object.isFrozen(AQ.PROVENANCE_LABELS) && Object.isFrozen(AQ.ERROR_MESSAGES)"))

                # fmt()/money()/signed(): never fabricate, never re-round Decimal strings.
                formatted = page.evaluate("""() => [
                    AQ.fmt(null), AQ.fmt(undefined), AQ.fmt(''), AQ.fmt(NaN), AQ.fmt(Infinity),
                    AQ.fmt(0), AQ.fmt(1234.56789), AQ.fmt(1234.56789, {digits: 2}), AQ.fmt('2650.123456789'),
                    AQ.fmt(true), AQ.fmt(false), AQ.fmt('Unavailable'),
                    AQ.money('10000'), AQ.money('-12.5'), AQ.money('0.123456'), AQ.money('5', {currency: 'usdt'}),
                    AQ.money(null), AQ.money('n/a'),
                    AQ.signed('12.5'), AQ.signed('-3'), AQ.signed('0.00'), AQ.signed(2), AQ.signed(null)]""")
                self.assertEqual(formatted, [
                    "—", "—", "—", "—", "—", "0", "1,234.5679", "1,234.57", "2650.123456789",
                    "Yes", "No", "Unavailable",
                    "$10,000.00", "-$12.50", "$0.123456", "5.00 USDT", "—", "n/a",
                    "+12.5", "-3", "0.00", "+2", "—"])
                cells = page.evaluate("""() => {
                    const t = AQ.table(null, ['A', 'B'], [['2650.10', NaN]]);
                    const c = t.tBodies[0].rows[0].cells;
                    return [c[0].textContent, c[0].className, c[1].textContent];
                }""")
                self.assertEqual(cells, ["2650.10", "num", "—"])

                # isPositiveDecimal(): parity with Python Decimal on representative inputs.
                from decimal import Decimal, InvalidOperation

                def engine_accepts(text: str) -> bool:
                    try:
                        value = Decimal(text)
                    except (InvalidOperation, ValueError):
                        return False
                    return value.is_finite() and value > 0

                samples = ["1", "0", "-1", "+0.5", ".5", "5.", ".", "", " ", "1e5", "1E+5", "0e-10", "-0",
                           " 1 ", "\t1\n", "1 0", "\u00a01", "\u30001", "1_000", "_1", "1__0", "1_", "_",
                           "1e_5", "1._0", "\u0663", "\u0661\u0662", "\uff11", "\U0001d7cf5", "\u00b2",
                           "Infinity", "-inf", "NaN", "sNaN", "1e", "e5", "0x10", "1.2.3", "1e5e5",
                           "1e-999999", "1e999999999999999999", "1e1000000000000000000",
                           "10e999999999999999999", "1e-1999999999999999997", "1e-1999999999999999998",
                           "10e-1999999999999999998", "0.1e1000000000000000000", "\u200b1", "1\x002",
                           "_ 1", " _1_ ", "2650.00", "0.000001", "abc", "1,000"]
                accepted = page.evaluate("xs => xs.map(x => AQ.isPositiveDecimal(x))", samples)
                self.assertEqual(dict(zip(samples, accepted)), {s: engine_accepts(s) for s in samples})
                self.assertEqual(page.evaluate("[AQ.isPositiveDecimal(1), AQ.isPositiveDecimal(null)]"),
                                 [False, False])
                self.assertEqual(page.evaluate(
                    "[AQ.validTicketNumber('1'), AQ.validTicketNumber('1'.padEnd(32, '0')),"
                    " AQ.validTicketNumber('1'.padEnd(33, '0')), AQ.validTicketNumber('0')]"),
                    [True, True, False, False])

                # errorMessage(): mapped sentence plus raw code; Error objects in alertNear/panelState.
                mapped = page.evaluate("""() => {
                    const err = new Error('risk_limit_out_of_bounds');
                    const net = new Error('operation_failed'); net.status = 0;
                    const control = document.createElement('button');
                    document.body.append(control);
                    const node = AQ.alertNear(control, err);
                    const p = AQ.panel(document.body, 'Risk');
                    AQ.panelState(p, 'error', {error: new Error('candles_unavailable')});
                    const block = p.body.querySelector('.state-block');
                    return {known: AQ.errorMessage(err), unknown: AQ.errorMessage('brand_new_code'),
                            obj: AQ.errorMessage({error: 'runner_busy'}), net: AQ.errorMessage(net),
                            alertText: node.firstChild.textContent,
                            alertCode: node.querySelector('.error-code').textContent,
                            stateText: block.querySelector('.state-message').textContent,
                            stateCode: block.querySelector('.state-code').textContent};
                }""")
                self.assertEqual(mapped["known"], {
                    "message": "Each limit must be a positive number no higher than its shipped ceiling.",
                    "code": "risk_limit_out_of_bounds"})
                self.assertEqual(mapped["unknown"], {
                    "message": "The workstation could not complete this operation.", "code": "brand_new_code"})
                self.assertEqual(mapped["obj"], {"message": "Stop the autonomous runner first.",
                                                 "code": "runner_busy"})
                self.assertEqual(mapped["net"]["code"], "operation_failed")
                self.assertIn("could not be reached", mapped["net"]["message"])
                self.assertEqual(mapped["alertText"],
                                 "Each limit must be a positive number no higher than its shipped ceiling.")
                self.assertEqual(mapped["alertCode"], "Code: risk_limit_out_of_bounds")
                self.assertEqual(mapped["stateText"], "Candles are unavailable from this source right now.")
                self.assertEqual(mapped["stateCode"], "Code: candles_unavailable")

                self.assertEqual(page.evaluate("AQ.formatTime('2026-01-02T03:04:05Z')"), "2026-01-02 03:04:05 UTC")
                self.assertEqual(page.evaluate("AQ.formatTime(null)"), "—")

                # Preference_Store: normalization, storage writes, aq:prefs event, applyPrefs.
                defaults = {"timezone": "UTC", "density": "comfortable", "autoRefresh": True}
                self.assertEqual(page.evaluate("document.documentElement.dataset.density"), "comfortable")
                raws = [None, "", "not json", "null", "42", "[1,2]", '"UTC"', "{}",
                        '{"timezone":"Asia/Jakarta","density":"compact","autoRefresh":false}',
                        '{"timezone":"utc","density":"Compact","autoRefresh":"false","apiKey":"secret"}',
                        '{"timezone":"local","autoRefresh":0,"extra":1}',
                        '{"__proto__":{"polluted":true},"density":"compact"}']
                normalized = page.evaluate("""raws => raws.map(r => {
                    const p = AQ.normalizePrefs(r);
                    return {prefs: {...p}, keys: Object.keys(p), frozen: Object.isFrozen(p)};
                })""", raws)
                expected = [defaults] * 8 + [
                    {"timezone": "Asia/Jakarta", "density": "compact", "autoRefresh": False},
                    defaults,
                    {"timezone": "local", "density": "comfortable", "autoRefresh": True},
                    {"timezone": "UTC", "density": "compact", "autoRefresh": True},
                ]
                self.assertEqual([n["prefs"] for n in normalized], expected)
                for n in normalized:
                    self.assertEqual(n["keys"], ["timezone", "density", "autoRefresh"])
                    self.assertTrue(n["frozen"])
                objects = page.evaluate("""() => {
                    const proto = JSON.parse('{"__proto__":{"density":"compact","polluted":true}}');
                    const inherited = Object.create({density: 'compact'});
                    return {proto: {...AQ.normalizePrefs(proto)}, inherited: {...AQ.normalizePrefs(inherited)},
                            num: {...AQ.normalizePrefs(7)}, arr: {...AQ.normalizePrefs([['density', 'compact']])},
                            polluted: ({}).polluted === undefined && Object.prototype.polluted === undefined,
                            defaultsFrozen: Object.isFrozen(AQ.PREF_DEFAULTS), key: AQ.PREF_KEY};
                }""")
                for name in ("proto", "inherited", "num", "arr"):
                    self.assertEqual(objects[name], defaults, name)
                self.assertTrue(objects["polluted"])
                self.assertTrue(objects["defaultsFrozen"])
                self.assertEqual(objects["key"], "aq.prefs")

                saved = page.evaluate("""() => {
                    const writes = {};
                    const fake = {getItem: k => (k in writes ? writes[k] : null),
                                  setItem: (k, v) => { writes[k] = String(v); }};
                    const broken = {getItem: () => { throw new Error('denied'); },
                                    setItem: () => { throw new Error('denied'); }};
                    const events = [];
                    const listener = e => events.push({...e.detail});
                    window.addEventListener('aq:prefs', listener);
                    const first = AQ.savePrefs({density: 'compact', apiKey: 'sk-secret', timezone: 'Mars/Base',
                                                autoRefresh: 'yes'}, fake);
                    const densityAfterFirst = document.documentElement.dataset.density;
                    const second = AQ.savePrefs({autoRefresh: false}, fake);
                    const loaded = AQ.loadPrefs(fake);
                    const brokenLoad = AQ.loadPrefs(broken);
                    const brokenSave = AQ.savePrefs({density: 'comfortable'}, broken);
                    window.removeEventListener('aq:prefs', listener);
                    return {first: {...first}, second: {...second}, loaded: {...loaded}, writes,
                            stored: JSON.parse(writes['aq.prefs']), events, densityAfterFirst,
                            brokenLoad: {...brokenLoad}, brokenSave: {...brokenSave},
                            densityAfterBroken: document.documentElement.dataset.density};
                }""")
                self.assertEqual(saved["first"], {"timezone": "UTC", "density": "compact", "autoRefresh": True})
                self.assertEqual(saved["densityAfterFirst"], "compact")
                self.assertEqual(saved["second"], {"timezone": "UTC", "density": "compact", "autoRefresh": False})
                self.assertEqual(saved["loaded"], saved["second"])
                self.assertEqual(list(saved["writes"]), ["aq.prefs"])
                self.assertEqual(saved["stored"], saved["second"])
                self.assertEqual(list(saved["stored"]), ["timezone", "density", "autoRefresh"])
                self.assertNotIn("sk-secret", saved["writes"]["aq.prefs"])
                self.assertEqual(saved["events"], [saved["first"], saved["second"],
                                                   {"timezone": "UTC", "density": "comfortable",
                                                    "autoRefresh": True}])
                self.assertEqual(saved["brokenLoad"], defaults)
                self.assertEqual(saved["brokenSave"], {"timezone": "UTC", "density": "comfortable",
                                                       "autoRefresh": True})
                self.assertEqual(saved["densityAfterBroken"], "comfortable")

                # Real localStorage round trip, applied at load, and formatTime honoring the timezone pref.
                zone = page.evaluate("""() => {
                    const prefs = AQ.savePrefs({timezone: 'Asia/Jakarta', density: 'compact'});
                    return {stored: JSON.parse(localStorage.getItem('aq.prefs')), prefs: {...prefs},
                            density: document.documentElement.dataset.density,
                            jakarta: AQ.formatTime('2026-01-02T03:04:05Z'),
                            explicit: AQ.formatTime('2026-01-02T03:04:05Z', 'UTC')};
                }""")
                self.assertEqual(zone["stored"], {"timezone": "Asia/Jakarta", "density": "compact",
                                                  "autoRefresh": True})
                self.assertEqual(zone["density"], "compact")
                self.assertTrue(zone["jakarta"].startswith("2026-01-02 10:04:05 "), zone["jakarta"])
                self.assertNotIn("UTC", zone["jakarta"])
                self.assertEqual(zone["explicit"], "2026-01-02 03:04:05 UTC")
                page.reload()
                page.add_script_tag(content=source)
                reloaded = page.evaluate("""() => ({density: document.documentElement.dataset.density,
                    time: AQ.formatTime('2026-01-02T03:04:05Z'), local: AQ.applyPrefs({timezone: 'local'}).timezone,
                    localTime: AQ.formatTime('2026-01-02T03:04:05Z')})""")
                self.assertEqual(reloaded["density"], "compact")
                self.assertTrue(reloaded["time"].startswith("2026-01-02 10:04:05 "), reloaded["time"])
                self.assertEqual(reloaded["local"], "local")
                self.assertRegex(reloaded["localTime"], r"^2026-01-0[12] \d\d:\d\d:05 ")
                page.evaluate("() => { localStorage.removeItem('aq.prefs'); AQ.applyPrefs(null); }")
                self.assertEqual(page.evaluate("AQ.formatTime('2026-01-02T03:04:05Z')"), "2026-01-02 03:04:05 UTC")
                self.assertEqual(errors, [])
            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main()
