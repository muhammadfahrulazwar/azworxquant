"""Connections page: AI Gateway section (task 13.1 of the application-completion
spec, Requirements 15.1-15.6) and broker/exchange/wallet connectors (task 13.2,
Requirements 16.1-16.8).

The browser test reuses the live terminal + Playwright harness from
test_v6_mission18 and a loopback fake OpenAI-compatible gateway that only serves
model discovery. No real provider, paid service or real credential is used. It
skips when Playwright is unavailable unless AQ_REQUIRE_BROWSER=1.
"""

from contextlib import contextmanager
from importlib.util import find_spec
import http.server
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import threading
import unittest

from test_v6_mission18 import open_context, live, require_terminal


FIXTURE_KEY = "fixture-gateway-key-connections-13-1"
NINEROUTER = "http://127.0.0.1:20128/v1"
FIXTURE_MT5 = "fixture-mt5-demo-password-13-2"
# A syntactically valid public Solana address (the System Program id), never a private key.
FIXTURE_WALLET = "11111111111111111111111111111111"


@contextmanager
def fake_gateway():
    """Loopback gateway answering GET /v1/models with an `auto` route."""
    seen = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.headers.get("Authorization", ""))
            if self.path != "/v1/models":
                self.send_response(404)
                self.end_headers()
                return
            body = json.dumps({"data": [{"id": "auto"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args):
            return

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/v1", seen
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


class ConnectionsGatewayBrowserTests(unittest.TestCase):
    def _browser_available(self):
        if find_spec("playwright") is None:
            if os.getenv("AQ_REQUIRE_BROWSER") == "1":
                self.fail("Playwright is required")
            self.skipTest("Playwright is required")

    def test_ai_gateway_section_secret_handling_and_paid_gate(self):
        require_terminal()
        self._browser_available()
        from playwright.sync_api import expect, sync_playwright

        launch = {"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.getenv("AQ_PLAYWRIGHT_CHANNEL") else {}
        if os.getenv("AQ_OVERVIEW_BROWSER_EXECUTABLE"):
            launch = {"executable_path": os.environ["AQ_OVERVIEW_BROWSER_EXECUTABLE"]}

        with TemporaryDirectory() as temp, fake_gateway() as (gateway_url, seen), \
                live(Path(temp)) as (origin, token), \
                sync_playwright() as p, p.chromium.launch(**launch) as browser:
            page = browser.new_page(viewport={"width": 1280, "height": 1000})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin + "/#" + token)
            open_context(page, "Settings", "Connections")
            page.locator("summary", has_text="AI Gateway").click()
            expect(page.get_by_role("heading", level=1, name="Connections", exact=True)).to_be_visible()
            section = page.locator("#connections-ai-gateway")
            expect(section.get_by_role("heading", name="AI Gateway", exact=True)).to_be_visible()
            # The launch harness does not authorize paid inference (Req 15.4 input).
            expect(section.get_by_text("Paid inference: not authorized at launch", exact=False)).to_be_visible()

            # Req 15.5: 9Router is the default local preset.
            url = page.get_by_label("Gateway base URL")
            expect(url).to_have_value(NINEROUTER)
            expect(section.get_by_text("Local gateway: 9Router", exact=False)).to_be_visible()
            url.fill("http://127.0.0.1:1/v1")
            section.get_by_role("button", name="Use 9Router preset").click()
            expect(url).to_have_value(NINEROUTER)

            # Req 15.2: password input, autocomplete off, show/hide toggle, helper text.
            key = page.get_by_label("Gateway API key")
            expect(key).to_have_attribute("type", "password")
            expect(key).to_have_attribute("autocomplete", "off")
            helper_id = key.get_attribute("aria-describedby")
            self.assertTrue(helper_id)
            expect(page.locator("#" + helper_id)).to_contain_text("session memory only")
            key.fill(FIXTURE_KEY)
            show = section.get_by_role("button", name="Show API key")
            expect(show).to_have_attribute("aria-pressed", "false")
            show.click()
            expect(key).to_have_attribute("type", "text")
            hide = section.get_by_role("button", name="Hide API key")
            expect(hide).to_have_attribute("aria-pressed", "true")
            hide.click()
            expect(key).to_have_attribute("type", "password")

            # Req 15.1/15.4: paid tier with paid_authorized:false disables Save & Connect.
            save = section.get_by_role("button", name="Save & Connect")
            tier = page.get_by_label("Billing tier")
            expect(save).to_be_enabled()
            tier.select_option("paid")
            expect(save).to_be_disabled()
            note = section.get_by_text("Paid inference requires launch-time authorization.", exact=False)
            expect(note).to_be_visible()
            tier.select_option("free")
            expect(save).to_be_enabled()
            expect(note).to_be_hidden()
            section.get_by_text("Advanced budget settings", exact=True).click()
            expect(page.get_by_label("Spending budget (nano-USD)")).to_have_value("0")
            expect(page.get_by_label("Total token budget")).to_be_visible()

            # Test Connection against the fake loopback gateway keeps the key.
            url.fill(gateway_url)
            section.get_by_role("button", name="Show API key").click()
            section.get_by_role("button", name="Test Connection").click()
            expect(page.get_by_text("Connection OK · route auto", exact=True)).to_be_visible()
            expect(key).to_have_attribute("type", "password")  # re-masked on submission
            expect(key).to_have_value(FIXTURE_KEY)

            # Req 15.3: successful connect clears the key and shows route, tier, readiness.
            save.click()
            status = section.locator(".gateway-status")
            expect(status.get_by_text("gateway/auto", exact=False)).to_be_visible()
            expect(status.get_by_text("Free", exact=True)).to_be_visible()
            expect(status.get_by_text("Ready · held in session memory", exact=True)).to_be_visible()
            expect(key).to_have_value("")
            expect(key).to_have_attribute("type", "password")
            self.assertIn("Bearer " + FIXTURE_KEY, seen)

            # Req 15.6: the secret is absent from the DOM, storage and the URL.
            leaks = page.evaluate("""key => ({
              dom: document.documentElement.outerHTML.includes(key),
              text: document.body.innerText.includes(key),
              local: JSON.stringify(Object.assign({}, localStorage)).includes(key),
              session: JSON.stringify(Object.assign({}, sessionStorage)).includes(key),
              url: location.href.includes(key),
              inputs: [...document.querySelectorAll('input')].some(i => i.value.includes(key)),
            })""", FIXTURE_KEY)
            self.assertEqual(set(leaks.values()), {False}, leaks)

            # A reload shows the connected status from the backend, never the key.
            page.reload()
            page.locator("summary", has_text="AI Gateway").click()
            expect(page.get_by_role("heading", level=1, name="Connections", exact=True)).to_be_visible()
            expect(page.get_by_label("Gateway base URL")).to_have_value(gateway_url)
            expect(page.get_by_label("Gateway API key")).to_have_value("")
            expect(section.locator(".gateway-status").get_by_text(
                "Ready · held in session memory", exact=True)).to_be_visible()
            self.assertNotIn(FIXTURE_KEY, page.content())
            self.assertEqual(errors, [])

            saved = (Path(temp) / "jobs" / "gateway_provider.json").read_text(encoding="utf-8")
            self.assertNotIn(FIXTURE_KEY, saved)
            self.assertNotIn(FIXTURE_KEY, (Path(temp) / "server.log").read_text(encoding="utf-8", errors="replace"))

    def test_connector_cards_settings_secrets_test_and_disconnect(self):
        """Task 13.2, Requirements 16.1-16.8. Loopback only: the Solana RPC URL is a
        closed local port, no MT5 login is configured and no exchange key is real."""
        require_terminal()
        self._browser_available()
        from playwright.sync_api import expect, sync_playwright

        launch = {"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.getenv("AQ_PLAYWRIGHT_CHANNEL") else {}
        if os.getenv("AQ_OVERVIEW_BROWSER_EXECUTABLE"):
            launch = {"executable_path": os.environ["AQ_OVERVIEW_BROWSER_EXECUTABLE"]}
        utc_time = re.compile(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC")

        def saved_settings(response):
            return response.request.method == "POST" and response.url.endswith("/api/trading/settings")

        with TemporaryDirectory() as temp, fake_gateway() as (gateway_url, _seen), \
                live(Path(temp)) as (origin, token), \
                sync_playwright() as p, p.chromium.launch(**launch) as browser:
            page = browser.new_page(viewport={"width": 1280, "height": 1000})
            errors, posts, reads = [], [], []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("request", lambda r: posts.append(json.loads(r.post_data))
                    if r.method == "POST" and r.url.endswith("/api/trading/settings") else None)
            page.on("request", lambda r: reads.append(r.url)
                    if r.method == "GET" and r.url.endswith("/api/trading/connectors") else None)
            page.goto(origin + "/#" + token)
            open_context(page, "Settings", "Connections")
            page.locator("summary", has_text="AI Gateway").click()
            expect(page.get_by_role("heading", level=1, name="Connections", exact=True)).to_be_visible()

            # Connect the AI Gateway first so its session key can be checked after connector saves.
            gateway = page.locator("#connections-ai-gateway")
            page.get_by_label("Gateway base URL").fill(gateway_url)
            page.get_by_label("Gateway API key").fill(FIXTURE_KEY)
            gateway.get_by_role("button", name="Save & Connect").click()
            ready = gateway.locator(".gateway-status").get_by_text("Ready · held in session memory", exact=True)
            expect(ready).to_be_visible()

            # Req 16.8: safety statements.
            section = page.locator("#connections-connectors")
            safety = section.get_by_role("list", name="Connector safety")
            expect(safety).to_contain_text("Live execution is disabled for every connector")
            expect(safety).to_contain_text("MT5 requires a verified demo account")
            expect(safety).to_contain_text("never accepts private keys or seed phrases")

            # Req 16.1: one card per connector with every status field.
            cards = section.locator(".connector-card")
            expect(cards).to_have_count(4)
            paper = section.locator('[data-connector="paper"]')
            expect(paper.get_by_role("heading", name="Built-in Paper Account")).to_be_visible()
            expect(paper.locator(".badge", has_text="PAPER")).to_be_visible()
            expect(paper.get_by_text("Connected", exact=True)).to_be_visible()
            expect(paper.get_by_text("Ready (Simulated Paper Account)", exact=True)).to_be_visible()
            expect(paper.get_by_text("Paper execution", exact=False)).to_be_visible()
            for term in ("Mode", "Connection", "Status", "Capabilities", "Live execution",
                         "Last checked (UTC)", "Error detail"):
                expect(cards.locator("dt", has_text=term)).to_have_count(4)
            self.assertEqual(cards.locator("dt:text-is('Live execution') + dd").all_inner_texts(), ["Disabled"] * 4)
            checked_before = paper.locator("dt:text-is('Last checked (UTC)') + dd").inner_text()
            self.assertRegex(checked_before, utc_time)
            mt5 = section.locator('[data-connector="mt5"]')
            expect(mt5.get_by_text("Not connected", exact=True)).to_be_visible()
            self.assertNotEqual(mt5.locator("dt:text-is('Error detail') + dd").inner_text(), "None")

            # Req 16.2/16.4: forms; secrets are password inputs, never prefilled, with has_* indicators.
            form = page.locator("#connections-connector-settings")
            for label in ("MT5 demo login", "MT5 demo server", "Exchange", "Solana RPC URL", "Public wallet address"):
                expect(page.get_by_label(label, exact=True)).to_be_visible()
            expect(page.get_by_label("Use exchange testnet (sandbox)")).to_be_checked()
            secrets = {name: page.get_by_label(name, exact=True)
                       for name in ("MT5 demo password", "Exchange API key", "Exchange API secret")}
            for field in secrets.values():
                expect(field).to_have_attribute("type", "password")
                expect(field).to_have_attribute("autocomplete", "off")
                expect(field).to_have_value("")
            held = form.locator(".secret-held")
            expect(held.filter(has_text="No secret held")).to_have_count(3)

            # Req 16.3: save an MT5 password; every untouched secret, the AI key included, is "***".
            secrets["MT5 demo password"].fill(FIXTURE_MT5)
            page.get_by_label("Solana RPC URL", exact=True).fill("http://127.0.0.1:1/")
            page.get_by_label("Public wallet address", exact=True).fill(FIXTURE_WALLET)
            with page.expect_response(saved_settings) as first:
                form.get_by_role("button", name="Save connector settings").click()
            self.assertEqual(first.value.status, 200)
            expect(page.get_by_text("Connector settings saved.", exact=False)).to_be_visible()
            mt5_held = page.locator("#connector-mt5-password-held")
            expect(mt5_held).to_contain_text("Session secret held")
            expect(held.filter(has_text="No secret held")).to_have_count(2)
            expect(secrets["MT5 demo password"]).to_have_value("")
            self.assertEqual(len(posts), 1)
            self.assertEqual(posts[0]["mt5_password"], FIXTURE_MT5)
            for key in ("ai_api_key", "ccxt_api_key", "ccxt_api_secret"):
                self.assertEqual(posts[0][key], "***", key)
            self.assertEqual(posts[0]["solana_wallet"], FIXTURE_WALLET)
            solana = section.locator('[data-connector="solana"]')
            expect(solana.get_by_text("Solana RPC unreachable", exact=True)).to_be_visible()
            self.assertNotEqual(solana.locator("dt:text-is('Error detail') + dd").inner_text(), "None")

            # A second save with the password left blank keeps it ("***") and keeps the gateway key.
            page.get_by_label("MT5 demo server", exact=True).fill("Fixture-Demo")
            with page.expect_response(saved_settings) as second:
                form.get_by_role("button", name="Save connector settings").click()
            self.assertEqual(second.value.status, 200)
            expect(mt5_held).to_contain_text("Session secret held")
            self.assertEqual(len(posts), 2)
            self.assertEqual({posts[1][k] for k in ("ai_api_key", "mt5_password", "ccxt_api_key",
                                                    "ccxt_api_secret")}, {"***"})

            # Reload: the backend still holds both secrets; nothing is prefilled.
            page.reload()
            page.locator("summary", has_text="AI Gateway").click()
            expect(page.get_by_role("heading", level=1, name="Connections", exact=True)).to_be_visible()
            expect(page.locator("#connector-mt5-password-held")).to_contain_text("Session secret held")
            expect(page.get_by_label("MT5 demo password", exact=True)).to_have_value("")
            expect(page.get_by_label("MT5 demo server", exact=True)).to_have_value("Fixture-Demo")
            expect(ready).to_be_visible()

            # Req 16.6: Test re-reads GET /api/trading/connectors and shows the refreshed status.
            page.wait_for_timeout(1100)
            before = len(reads)
            section.get_by_role("button", name="Test Built-in Paper Account").click()
            expect(page.get_by_text("Built-in Paper Account: Ready (Simulated Paper Account)",
                                    exact=True)).to_be_visible()
            self.assertEqual(len(reads), before + 1)
            checked_after = paper.locator("dt:text-is('Last checked (UTC)') + dd").inner_text()
            self.assertRegex(checked_after, utc_time)
            self.assertNotEqual(checked_after, checked_before)

            # Req 16.7: read-only diagnostics show a result or the reported unavailability.
            diagnostics = page.locator("#connections-diagnostics")
            rows = diagnostics.locator("tbody tr")
            expect(rows).to_have_count(3)
            expect(rows.filter(has_text="Not run yet")).to_have_count(3)
            diagnostics.get_by_role("button", name="Run market diagnostics").click()
            expect(rows.filter(has_text="Checking…")).to_have_count(0, timeout=60_000)
            expect(rows.filter(has_text="Not run yet")).to_have_count(0)
            mt5_row = rows.filter(has_text="MT5 demo quote (XAU/USD)")
            expect(mt5_row).to_contain_text("Unavailable · The MT5 demo quote could not be read.")
            expect(mt5_row.locator(".badge", has_text="UNAVAILABLE")).to_be_visible()
            if find_spec("ccxt") is None:
                expect(rows.filter(has_text="Binance public ticker")).to_contain_text(
                    "Unavailable · The Binance public ticker could not be read.")
                expect(rows.filter(has_text="Binance closed 1-minute bar")).to_contain_text(
                    "Unavailable · The Binance closed one-minute bar could not be read.")

            # Req 16.5: Disconnect all asks first; Cancel keeps every secret.
            disconnect = page.locator("#connections-connector-settings").get_by_role(
                "button", name="Disconnect all credentials")
            disconnect.click()
            dialog = page.get_by_role("alertdialog", name="Disconnect all credentials?")
            expect(dialog).to_be_visible()
            dialog.get_by_role("button", name="Cancel").click()
            expect(dialog).to_be_hidden()
            expect(page.locator("#connector-mt5-password-held")).to_contain_text("Session secret held")
            expect(ready).to_be_visible()
            disconnect.click()
            dialog.get_by_role("button", name="Disconnect all").click()
            expect(dialog).to_be_hidden()
            expect(page.get_by_text("All session credentials disconnected.", exact=True)).to_be_visible()
            expect(page.locator("#connector-mt5-password-held")).to_contain_text("No secret held")
            expect(gateway.locator(".gateway-status").get_by_text(
                "No credential held this session", exact=True)).to_be_visible()

            # No secret reaches the DOM, storage, the URL, the settings file or the log.
            for secret in (FIXTURE_KEY, FIXTURE_MT5):
                leaks = page.evaluate("""key => ({
                  dom: document.documentElement.outerHTML.includes(key),
                  local: JSON.stringify(Object.assign({}, localStorage)).includes(key),
                  session: JSON.stringify(Object.assign({}, sessionStorage)).includes(key),
                  url: location.href.includes(key),
                  inputs: [...document.querySelectorAll('input')].some(i => i.value.includes(key)),
                })""", secret)
                self.assertEqual(set(leaks.values()), {False}, leaks)
            settings_file = (Path(temp) / "jobs" / "trading_settings.json").read_text(encoding="utf-8")
            self.assertNotIn(FIXTURE_MT5, settings_file)
            self.assertNotIn(FIXTURE_KEY, settings_file)
            log = (Path(temp) / "server.log").read_text(encoding="utf-8", errors="replace")
            self.assertNotIn(FIXTURE_MT5, log)
            self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
