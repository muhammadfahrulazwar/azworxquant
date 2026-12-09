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
                page.get_by_role("button", name="Trading Workstation").click()
                buy = page.get_by_role("button", name="BUY", exact=True)
                buy.click()
                expect(page.get_by_text("No open positions")).to_be_visible()
                page.locator("#aq-mode-select").select_option("semi-auto")
                expect(page.get_by_text("MODE: SEMI-AUTO")).to_be_visible()
                buy.click()
                page.get_by_role("button", name="Approve", exact=True).click()
                expect(page.get_by_role("button", name="Close Position")).to_be_visible()
                page.get_by_role("button", name="Close Position").click()
                expect(page.get_by_text("No open positions")).to_be_visible()

                page.get_by_role("button", name="Start Runner").click()
                poll(lambda: page.request.get(origin + "/api/trading/autonomous/status").json(),
                     lambda status: status["ticks_processed"] >= 7, timeout=30)
                page.get_by_role("button", name="EMERGENCY STOP", exact=True).click()
                expect(page.get_by_text("MODE: MANUAL (EMERGENCY STOPPED)")).to_be_visible()

            with live(root) as (origin, token):
                page.goto(f"{origin}/#{token}")
                page.get_by_role("button", name="Trading Workstation").click()
                expect(page.get_by_text("MODE: MANUAL (EMERGENCY STOPPED)")).to_be_visible()
                persisted = page.request.get(origin + "/api/trading/summary").json()
                self.assertTrue(persisted["emergency_stopped"])
                self.assertEqual(persisted["open_positions"], [])
                filled = [row for row in persisted["orders"] if row["status"] == "FILLED"]
                self.assertEqual({order["side"] for order in filled}, {"BUY", "SELL"})
                self.assertGreater(len(filled), 2)
