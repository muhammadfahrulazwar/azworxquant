"""Browser coverage for the Order_Ticket and Operating_Mode control (task 9.3).

Covers Requirements 7.1-7.9: the segmented Operating_Mode control (manual/
semi-auto/autonomous), the labelled BUY/SELL/HOLD ticket, client decimal
validation that blocks submission before any network call, Emergency-Stop
disabling of BUY/SELL (HOLD stays available), and the short-selling note.

Runs against the live loopback terminal from ``test_v6_mission18.live``. The
verified chart bundle is not required. Playwright is optional unless
``AQ_REQUIRE_BROWSER=1``; ``AQ_PLAYWRIGHT_CHANNEL`` selects the browser channel
(for example ``msedge``).
"""

from importlib.util import find_spec
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from test_v6_mission18 import live, require_terminal


def _require_browser(test):
    require_terminal()
    if find_spec("playwright") is None:
        if os.environ.get("AQ_REQUIRE_BROWSER") == "1":
            test.fail("mandatory browser dependencies unavailable")
        test.skipTest("browser dependencies unavailable")


def _launch_options():
    channel = os.environ.get("AQ_PLAYWRIGHT_CHANNEL")
    return {"channel": channel} if channel else {}


class OrderTicketBrowserTests(unittest.TestCase):
    @staticmethod
    def _open_workstation(page, origin, token):
        page.goto(f"{origin}/#{token}")
        page.get_by_role("link", name="Trading", exact=True).click()

    def test_modes_validation_manual_signal_and_short_note(self):
        _require_browser(self)
        from playwright.sync_api import expect, sync_playwright

        with TemporaryDirectory() as tmp, sync_playwright() as pw, \
                pw.chromium.launch(**_launch_options()) as browser:
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            with live(Path(tmp)) as (origin, token):
                self._open_workstation(page, origin, token)
                ticket = page.locator(".ws-ticket")
                buy = page.get_by_role("button", name="BUY", exact=True)
                price = page.locator("#aq-ticket-price")
                qty = page.locator("#aq-ticket-qty")

                # Req 7.1/7.6: the mode starts manual with its one-line behaviour.
                expect(page.get_by_role("radio", name="Manual", exact=True)).to_have_attribute("aria-checked", "true")
                expect(ticket.get_by_text("Records a signal for review.", exact=True)).to_be_visible()
                ticket.locator("summary", has_text="Order rules").click()
                # Req 7.9: short selling note is visible.
                expect(ticket.get_by_text("Short selling is disabled.", exact=False)).to_be_visible()
                # Req 7.1: every mode's one-line behaviour is visible before selection.
                for line in ("records a signal only", "needs your approval", "fills immediately on the paper"):
                    expect(ticket.locator(".mode-list").get_by_text(line, exact=False)).to_be_visible()

                # Req 7.5: a non-positive or non-numeric price blocks submission with an
                # inline field error and never reaches the network (no order recorded).
                for bad in ("abc", "-1", "0"):
                    price.fill(bad)
                    buy.click()
                    alert = ticket.get_by_role("alert").first
                    expect(alert).to_be_visible()
                    expect(alert).to_contain_text("positive decimal")
                    self.assertEqual(page.request.get(origin + "/api/trading/summary").json()["orders"], [])

                # Req 7.3/7.4: a valid manual BUY records a signal-only result and opens
                # no position (manual mode never fills on paper).
                price.fill("2650.00")
                qty.fill("0.5")
                buy.click()
                expect(ticket.get_by_text("Last BUY result: signal_only", exact=False)).to_be_visible()
                summary = page.request.get(origin + "/api/trading/summary").json()
                self.assertEqual(summary["open_positions"], [])
                self.assertEqual(summary["orders"], [])

                # Req 7.1: the segmented control selects the mode with the arrow keys.
                page.get_by_role("radio", name="Manual", exact=True).focus()
                page.keyboard.press("ArrowRight")
                expect(page.get_by_role("radio", name="Semi-auto", exact=True)).to_have_attribute(
                    "aria-checked", "true")

                # Req 7.10: selecting a Watchlist quote prefills the price and shows the
                # quote's Provenance_Label; editing the price clears that label.
                price.fill("")
                page.locator(".ws-watchlist .watch-row", has_text="XAU/USD").click()
                expect(price).to_have_value(re.compile(r"^\d+(\.\d+)?$"))
                prefill = ticket.get_by_text("Paper reference prefilled from the XAU/USD watchlist quote", exact=False)
                expect(prefill).to_be_visible()
                expect(prefill.locator("[data-provenance='SYNTHETIC']")).to_be_visible()
                price.fill("2650.00")
                expect(prefill).to_have_count(0)
                edited = ticket.get_by_text("Operator-entered paper reference", exact=False)
                expect(edited).to_be_visible()
                expect(edited.locator("[data-provenance]")).to_have_count(0)
            self.assertEqual(errors, [])

    def test_emergency_stop_disables_buy_and_sell_but_not_hold(self):
        _require_browser(self)
        from playwright.sync_api import expect, sync_playwright

        with TemporaryDirectory() as tmp, sync_playwright() as pw, \
                pw.chromium.launch(**_launch_options()) as browser:
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            with live(Path(tmp)) as (origin, token):
                self._open_workstation(page, origin, token)
                ticket = page.locator(".ws-ticket")
                buy = page.get_by_role("button", name="BUY", exact=True)
                sell = page.get_by_role("button", name="SELL", exact=True)
                hold = page.get_by_role("button", name="HOLD", exact=True)
                expect(buy).to_be_enabled()

                # The global Emergency Stop (top bar) dispatches aq:trading-changed, so the
                # ticket refreshes and disables BUY/SELL while leaving HOLD available (Req 7.8).
                page.get_by_role("button", name="Emergency Stop", exact=True).click()
                page.get_by_role("button", name="Activate Emergency Stop", exact=True).click()
                expect(page.get_by_text("Emergency Stop is active. Clear Emergency Stop before submitting BUY or SELL.")).to_be_visible()
                expect(buy).to_be_disabled()
                expect(sell).to_be_disabled()
                expect(hold).to_be_enabled()
                expect(ticket.get_by_text("Clear Emergency Stop before submitting", exact=False)).to_be_visible()
            self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
