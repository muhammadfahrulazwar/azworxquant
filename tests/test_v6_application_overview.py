"""Overview page: operational paper panels alongside the preserved research dashboard.

These tests cover task 10 of the application-completion spec (Requirements 5.1-5.7).
They reuse the live terminal + Playwright harness from test_v6_mission18 and skip
gracefully when the verified chart bundle or a browser is unavailable, unless
AQ_REQUIRE_BROWSER=1 forces a hard failure. The existing mission18/mission29
overview assertions are intentionally left untouched; this file only adds new
coverage for the operational panels.
"""

from importlib.util import find_spec
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import urllib.request

from test_v6_mission18 import open_context, live, require_terminal


def _trading_call(client, path, body=None):
    """Reach a non-/api/v1 trading route through the client's cookie-aware opener.

    Client.call() always prefixes /api/v1, so the /api/trading/* routes need a
    raw request. POST carries the local Origin/X-AQ-Local/JSON guard headers.
    """
    data = None if body is None else json.dumps(body).encode()
    headers = {} if data is None else {
        "Origin": client.origin, "X-AQ-Local": "1", "Content-Type": "application/json",
    }
    request = urllib.request.Request(client.origin + path, data=data, headers=headers)
    with client.opener.open(request, timeout=12) as response:
        return response.code, json.load(response)


class OverviewOperationalTests(unittest.TestCase):
    def test_overview_shows_paper_panels_and_recent_order(self):
        require_terminal()
        bundle, license_file = (os.getenv(key) for key in ("AQ_LIGHTWEIGHT_BUNDLE", "AQ_LIGHTWEIGHT_LICENSE"))
        if not bundle or not license_file or find_spec("playwright") is None:
            if os.getenv("AQ_REQUIRE_BROWSER") == "1":
                self.fail("Playwright and verified chart assets required")
            self.skipTest("Playwright and verified chart assets required")
        from playwright.sync_api import expect, sync_playwright

        launch = {"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.getenv("AQ_PLAYWRIGHT_CHANNEL") else {}
        if os.getenv("AQ_OVERVIEW_BROWSER_EXECUTABLE"):
            launch = {"executable_path": os.environ["AQ_OVERVIEW_BROWSER_EXECUTABLE"]}
        with TemporaryDirectory() as temp, live(Path(temp), ("--bundle", bundle, "--license", license_file)) as (
            origin, token
        ), sync_playwright() as p, p.chromium.launch(**launch) as browser:
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin + "/#" + token)
            open_context(page, "Intelligence", "Research Overview")

            # The preserved research dashboard still renders its one-click control and
            # its empty "No jobs yet." state on a fresh workspace (Requirement 5.7).
            expect(page.get_by_role("button", name="Run complete research preview")).to_be_visible()
            expect(page.get_by_text("No jobs yet.", exact=False)).to_be_visible()

            # Paper account stat tiles carry the PAPER provenance label (Requirement 5.1).
            account = page.locator(".panel").filter(
                has=page.get_by_role("heading", name="Paper account", exact=True))
            expect(account.get_by_role("heading", name="Equity", exact=True)).to_be_visible()
            expect(account.get_by_role("heading", name="Cash balance", exact=True)).to_be_visible()
            expect(account.get_by_role("heading", name="Operating mode", exact=True)).to_be_visible()
            expect(account.locator(".prov-paper").first).to_be_visible()

            # Paper equity panel is present with its PAPER label (Requirement 5.2).
            equity = page.locator(".panel").filter(
                has=page.get_by_role("heading", name="Paper equity (USD)", exact=True))
            expect(equity).to_be_visible()
            expect(equity.locator(".prov-paper").first).to_be_visible()

            # Market watch lists the synthetic XAU/USD instrument with a SYNTHETIC badge (Requirement 5.3).
            market = page.locator(".panel").filter(
                has=page.get_by_role("heading", name="Market watch", exact=True))
            expect(market.get_by_role("cell", name="XAU/USD", exact=True)).to_be_visible()
            expect(market.get_by_text("SYNTHETIC", exact=True).first).to_be_visible()

            # Runner + AI gateway + research-session activity panel (Requirement 5.4).
            activity = page.locator(".panel").filter(
                has=page.get_by_role("heading", name="Activity and status", exact=True))
            expect(activity.get_by_role("heading", name="Autonomous runner", exact=True)).to_be_visible()
            expect(activity.get_by_role("heading", name="AI gateway", exact=True)).to_be_visible()
            expect(activity.get_by_role("heading", name="Latest research session", exact=True)).to_be_visible()

            # System status: dependency readiness table and historical admission gates (Requirement 5.5).
            expect(page.get_by_role("heading", name="System readiness", exact=True)).to_be_visible()
            expect(page.get_by_role("columnheader", name="Installed version", exact=True)).to_be_visible()
            expect(page.get_by_role("heading", name="Historical admission", exact=True)).to_be_visible()
            expect(page.get_by_role("cell", name="human-owner-approval", exact=True)).to_be_visible()

            # Recent paper orders starts empty (Requirement 5.6).
            orders = page.locator(".panel").filter(
                has=page.get_by_role("heading", name="Recent paper orders", exact=True))
            expect(orders.get_by_text("No paper orders yet.", exact=False)).to_be_visible()

            # Create one paper order through the authenticated browser context, then reload.
            headers = {"Origin": origin, "X-AQ-Local": "1", "Content-Type": "application/json"}
            mode = page.request.post(origin + "/api/trading/mode",
                                     headers=headers, data=json.dumps({"mode": "semi-auto"}))
            self.assertTrue(mode.ok, mode.text())
            signal = page.request.post(origin + "/api/trading/signal", headers=headers, data=json.dumps({
                "symbol": "XAU/USD", "decision": "BUY", "price": "2650.00", "qty": "1.0",
                "strategy": "S2", "reason": "overview panel test order",
            }))
            self.assertTrue(signal.ok, signal.text())
            self.assertEqual(signal.json()["result"]["status"], "pending_approval")

            page.reload()
            orders = page.locator(".panel").filter(
                has=page.get_by_role("heading", name="Recent paper orders", exact=True))
            expect(orders.get_by_role("cell", name="XAU/USD", exact=True)).to_be_visible(timeout=15000)
            expect(orders.get_by_role("cell", name="BUY", exact=True)).to_be_visible()
            expect(orders.get_by_text("PENDING_APPROVAL", exact=True)).to_be_visible()

            # The research dashboard remains reachable after the order is recorded.
            expect(page.get_by_role("button", name="Run complete research preview")).to_be_visible()

            self.assertEqual(errors, [])

    def test_summary_orders_feed_recent_orders_panel(self):
        """API-level guard: a semi-auto signal is persisted and surfaced by the
        summary the Overview recent-orders panel reads (Requirement 5.6)."""
        require_terminal()
        from test_v6_mission18 import open_context, Client

        with TemporaryDirectory() as temp, live(Path(temp)) as (origin, token):
            client = Client(origin)
            client.login(token)
            status, _ = _trading_call(client, "/api/trading/mode", {"mode": "semi-auto"})
            self.assertEqual(status, 200)
            status, payload = _trading_call(client, "/api/trading/signal", {
                "symbol": "XAU/USD", "decision": "BUY", "price": "2650.00", "qty": "1.0",
                "strategy": "S2", "reason": "overview order",
            })
            self.assertEqual(status, 200)
            self.assertEqual(payload["result"]["status"], "pending_approval")
            summary = _trading_call(client, "/api/trading/summary")[1]
            recent = summary["orders"][:5]
            self.assertTrue(recent, summary)
            top = recent[0]
            self.assertEqual((top["symbol"], top["side"], top["status"]),
                             ("XAU/USD", "BUY", "PENDING_APPROVAL"))


if __name__ == "__main__":
    unittest.main()
