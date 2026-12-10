"""Browser coverage for the paper workstation controls and restart recovery."""

from importlib.util import find_spec
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_v6_mission18 import live, poll, require_terminal


class TradingBrowserTests(unittest.TestCase):
    def test_paper_workstation_reopens_filled_orders(self):
        require_terminal()
        if find_spec("playwright") is None:
            if os.environ.get("AQ_REQUIRE_BROWSER") == "1":
                self.fail("mandatory browser dependencies unavailable")
            self.skipTest("browser dependencies unavailable")
        from playwright.sync_api import expect, sync_playwright

        options = {"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.environ.get("AQ_PLAYWRIGHT_CHANNEL") else {}
        with TemporaryDirectory() as tmp, sync_playwright() as playwright, playwright.chromium.launch(**options) as browser:
            page = browser.new_page()
            root = Path(tmp)
            with live(root) as (origin, token):
                page.goto(f"{origin}/#{token}")
                page.get_by_role("link", name="Trading", exact=True).click()
                buy = page.get_by_role("button", name="BUY", exact=True)
                buy.click()
                expect(page.get_by_text("No open positions")).to_be_visible()
                # Operating_Mode is a segmented radiogroup (task 9.3); pick Semi-auto by role.
                page.get_by_role("radio", name="Semi-auto", exact=True).click()
                expect(page.get_by_role("radio", name="Semi-auto", exact=True)).to_have_attribute("aria-checked", "true")
                buy.click()
                page.get_by_role("button", name="Orders", exact=True).click()
                page.get_by_role("button", name="Approve", exact=True).click()
                page.get_by_role("button", name="Positions", exact=True).click()
                expect(page.get_by_role("button", name="Close Position", exact=True)).to_be_visible()
                # Close now confirms in a danger dialog (task 9.4). The row button is
                # "Close Position"; the dialog confirm is "Close position" (different
                # case). Playwright exact matches are case-sensitive, so these select
                # distinct controls.
                page.get_by_role("button", name="Close Position", exact=True).click()
                page.get_by_role("button", name="Close position", exact=True).click()
                expect(page.get_by_text("No open positions")).to_be_visible()

                page.get_by_role("button", name="Start Runner").click()
                poll(lambda: page.request.get(origin + "/api/trading/autonomous/status").json(),
                     lambda status: status["ticks_processed"] >= 7, timeout=30)
                # Emergency Stop is the global top-bar control; it confirms in a dialog.
                page.get_by_role("button", name="Emergency Stop", exact=True).click()
                page.get_by_role("button", name="Activate Emergency Stop", exact=True).click()
                expect(page.get_by_text("Emergency Stop is active. Clear Emergency Stop before submitting BUY or SELL.")).to_be_visible()

            with live(root) as (origin, token):
                page.goto(f"{origin}/#{token}")
                page.get_by_role("link", name="Trading", exact=True).click()
                expect(page.get_by_text("Emergency Stop is active. Clear Emergency Stop before submitting BUY or SELL.")).to_be_visible()
                persisted = page.request.get(origin + "/api/trading/summary").json()
                self.assertTrue(persisted["emergency_stopped"])
                self.assertEqual(persisted["open_positions"], [])
                filled = [row for row in persisted["orders"] if row["status"] == "FILLED"]
                self.assertEqual({order["side"] for order in filled}, {"BUY", "SELL"})
                self.assertGreater(len(filled), 2)
