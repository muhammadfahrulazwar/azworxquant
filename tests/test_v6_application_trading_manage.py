"""Browser coverage for Trading Workstation positions and orders management (task 9.4).

Covers the position and order columns (Req 8.1, 8.3), the confirm-dialog close
(Req 8.2), approval of a PENDING_APPROVAL intent (Req 8.4), refresh after each
action (Req 8.5), and the reset dialog with its starting balance (Req 8.6) and
``runner_busy`` message (Req 8.7). Skips when browser dependencies are absent
unless ``AQ_REQUIRE_BROWSER=1`` enforces them.
"""

from decimal import Decimal
from importlib.util import find_spec
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_v6_mission18 import live, poll, require_terminal

POSITION_COLUMNS = ["Symbol", "Side", "Quantity", "Entry price", "Current price", "Unrealized PnL",
                    "Stop loss", "Take profit", "Strategy", "Open time"]
ORDER_COLUMNS = ["Time", "Symbol", "Side", "Quantity", "Price", "Fee", "Strategy", "Status", "Reason"]


class TradingManageBrowserTests(unittest.TestCase):
    def test_close_confirm_approve_and_reset_runner_busy(self):
        require_terminal()
        if find_spec("playwright") is None:
            if os.environ.get("AQ_REQUIRE_BROWSER") == "1":
                self.fail("mandatory browser dependencies unavailable")
            self.skipTest("browser dependencies unavailable")
        from playwright.sync_api import expect, sync_playwright

        options = {"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.environ.get("AQ_PLAYWRIGHT_CHANNEL") else {}
        with TemporaryDirectory() as tmp, sync_playwright() as playwright, playwright.chromium.launch(**options) as browser:
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            with live(Path(tmp)) as (origin, token):
                summary = lambda: page.request.get(origin + "/api/trading/summary").json()  # noqa: E731
                page.goto(f"{origin}/#{token}")
                page.get_by_role("link", name="Trading", exact=True).click()
                page.get_by_role("radio", name="Semi-auto", exact=True).click()
                expect(page.get_by_role("radio", name="Semi-auto", exact=True)).to_have_attribute("aria-checked", "true")
                page.get_by_role("button", name="BUY", exact=True).click()

                # Orders table columns and a pending intent with Approve (Req 8.3, 8.4).
                page.get_by_role("button", name="Orders", exact=True).click()
                orders = page.get_by_role("region", name="Paper orders and intents")
                for name in ORDER_COLUMNS:
                    expect(orders.get_by_role("columnheader", name=name, exact=True)).to_be_visible()
                expect(orders.get_by_text("PENDING_APPROVAL", exact=True)).to_be_visible()
                orders.get_by_role("button", name="Approve", exact=True).click()

                # Approval refreshes positions and orders (Req 8.5).
                expect(orders.get_by_text("FILLED", exact=True).first).to_be_visible()
                expect(orders.get_by_role("button", name="Approve", exact=True)).to_have_count(0)
                page.get_by_role("button", name="Transactions", exact=True).click()
                expect(page.get_by_role("region", name="Paper transactions").get_by_role("cell", name="XAU/USD")
                       ).to_be_visible()
                page.get_by_role("button", name="Positions", exact=True).click()
                positions = page.get_by_role("region", name="Open paper positions")
                for name in POSITION_COLUMNS:
                    expect(positions.get_by_role("columnheader", name=name, exact=True)).to_be_visible()

                # Close confirms in a dialog; Cancel sends nothing (Req 8.2).
                dialog = page.get_by_role("alertdialog")
                positions.get_by_role("button", name="Close Position", exact=True).click()
                expect(dialog.get_by_role("heading", name="Close position?")).to_be_visible()
                dialog.get_by_role("button", name="Cancel", exact=True).click()
                expect(dialog).to_have_count(0)
                self.assertEqual(len(summary()["open_positions"]), 1)
                positions.get_by_role("button", name="Close Position", exact=True).click()
                dialog.get_by_role("button", name="Close position", exact=True).click()
                expect(page.get_by_text("No open positions")).to_be_visible()
                self.assertEqual(summary()["open_positions"], [])

                # Reset asks for a starting balance; an invalid value keeps the dialog
                # open, and a running runner yields the runner_busy message (Req 8.6, 8.7).
                page.get_by_role("button", name="Start Runner", exact=True).click()
                poll(lambda: page.request.get(origin + "/api/trading/autonomous/status").json(),
                     lambda status: status["state"] == "running")
                page.locator("summary", has_text="Account tools").click()
                reset = page.get_by_role("button", name="Reset paper account…", exact=True)
                reset.click()
                balance = dialog.get_by_label("Starting balance", exact=True)
                balance.fill("ten thousand")
                dialog.get_by_role("button", name="Reset paper account", exact=True).click()
                expect(dialog.get_by_text("Enter the starting balance as a positive decimal", exact=False)).to_be_visible()
                balance.fill("5000.00")
                dialog.get_by_role("button", name="Reset paper account", exact=True).click()
                expect(dialog).to_have_count(0)
                expect(page.get_by_role("alert").filter(has_text="Stop the autonomous runner first.")).to_be_visible()
                self.assertNotEqual(Decimal(summary()["cash_balance"]), Decimal("5000.00"))

                page.get_by_role("button", name="Stop Runner", exact=True).click()
                poll(lambda: page.request.get(origin + "/api/trading/autonomous/status").json(),
                     lambda status: status["state"] == "stopped")
                reset.click()
                dialog.get_by_label("Starting balance", exact=True).fill("5000.00")
                dialog.get_by_role("button", name="Reset paper account", exact=True).click()
                expect(page.get_by_text("Paper account reset to", exact=False).first).to_be_visible()
                poll(summary, lambda s: Decimal(s["cash_balance"]) == Decimal("5000.00"))
                expect(page.get_by_text("No open positions")).to_be_visible()
                page.get_by_role("button", name="Orders", exact=True).click()
                expect(page.get_by_text("No paper orders or intents yet.")).to_be_visible()
            self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
