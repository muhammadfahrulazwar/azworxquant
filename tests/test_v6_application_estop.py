"""Browser coverage for the global Emergency Stop control (Requirements 10.1-10.6).

Runs against the live loopback terminal from ``test_v6_mission18.live``. Playwright is
optional unless ``AQ_REQUIRE_BROWSER=1``; ``AQ_PLAYWRIGHT_CHANNEL`` selects the browser
channel (for example ``msedge``).
"""

from __future__ import annotations

from importlib.util import find_spec
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from test_v6_mission18 import live, require_terminal

ACTIVE_ELEMENT = "document.activeElement ? document.activeElement.textContent : ''"
DANGER = """() => {
    const button = document.querySelector('#top-actions .estop');
    const token = getComputedStyle(document.documentElement).getPropertyValue('--danger').trim();
    return {token, background: getComputedStyle(button).backgroundColor};
}"""


def rgb(value: str) -> str:
    """Return a CSS ``rgb()`` string for a ``#rrggbb`` token value."""
    match = re.fullmatch(r"#([0-9a-fA-F]{6})", value)
    if match is None:
        return value
    red, green, blue = (int(match[1][i:i + 2], 16) for i in (0, 2, 4))
    return f"rgb({red}, {green}, {blue})"


class EmergencyStopBrowserTests(unittest.TestCase):
    def test_global_emergency_stop_confirm_banner_restart_and_clear(self) -> None:
        require_terminal()
        if find_spec("playwright") is None:
            if os.environ.get("AQ_REQUIRE_BROWSER") == "1":
                self.fail("mandatory browser dependencies unavailable")
            self.skipTest("browser dependencies unavailable")
        from playwright.sync_api import expect, sync_playwright

        options = {"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.environ.get("AQ_PLAYWRIGHT_CHANNEL") else {}
        with TemporaryDirectory() as tmp, sync_playwright() as playwright, \
                playwright.chromium.launch(**options) as browser:
            root = Path(tmp)
            errors: list[str] = []
            context = browser.new_context(viewport={"width": 1440, "height": 1000})
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            estop = page.get_by_role("button", name="Emergency Stop", exact=True)
            any_estop = page.get_by_role("button", name=re.compile(r"^emergency stop$", re.I))
            banner = page.locator("#estop-status .estop-banner")
            dialog = page.locator(".dialog")

            def summary(origin: str) -> dict:
                return page.request.get(origin + "/api/trading/summary").json()

            with live(root) as (origin, token):
                # Not on the login view (unauthenticated context).
                login = browser.new_context().new_page()
                login.goto(origin + "/")
                expect(login.get_by_role("heading", name="Unlock local session")).to_be_visible()
                expect(login.get_by_role("button", name="Emergency Stop", exact=True)).to_have_count(0)
                login.context.close()

                page.goto(origin + "/#" + token)
                expect(page.get_by_role("heading", level=1, name="Trading", exact=True)).to_be_visible()

                # Req 10.1, 10.6: one control in the top bar on every page, danger styled and
                # separated from the navigation links.
                for name in ["Trading", "Intelligence", "Settings"]:
                    page.get_by_role("link", name=name, exact=True).click()
                    expect(page.get_by_role("heading", level=1, name=name, exact=True)).to_be_visible()
                    expect(estop).to_be_visible()
                    expect(any_estop).to_have_count(1)
                    expect(page.locator("#top-actions").get_by_role("button", name="Emergency Stop")).to_have_count(1)
                    expect(page.locator("#sidebar").get_by_role("button", name="Emergency Stop")).to_have_count(0)
                expect(estop).to_have_class(re.compile(r"\bestop\b"))
                expect(estop.locator("svg[aria-hidden='true']")).to_have_count(1)
                colors = page.evaluate(DANGER)
                self.assertTrue(colors["token"], colors)
                self.assertEqual(colors["background"], rgb(colors["token"]), colors)
                nav_box = page.locator("#sidebar").bounding_box()
                stop_box = estop.bounding_box()
                self.assertGreater(stop_box["x"], nav_box["x"] + nav_box["width"])
                expect(banner).to_have_count(0)

                # Req 10.2: the dialog opens with focus on Cancel and traps Tab.
                estop.click()
                expect(dialog).to_be_visible()
                expect(dialog.get_by_role("heading", name="Activate Emergency Stop?")).to_be_visible()
                self.assertEqual(page.evaluate(ACTIVE_ELEMENT), "Cancel")
                page.keyboard.press("Tab")
                self.assertEqual(page.evaluate(ACTIVE_ELEMENT), "Activate Emergency Stop")
                page.keyboard.press("Tab")
                self.assertEqual(page.evaluate(ACTIVE_ELEMENT), "Cancel")
                page.keyboard.press("Shift+Tab")
                self.assertEqual(page.evaluate(ACTIVE_ELEMENT), "Activate Emergency Stop")

                # Escape and Cancel change nothing.
                page.keyboard.press("Escape")
                expect(dialog).to_have_count(0)
                self.assertTrue(estop.evaluate("node => document.activeElement === node"))
                estop.click()
                dialog.get_by_role("button", name="Cancel", exact=True).click()
                expect(dialog).to_have_count(0)
                self.assertFalse(summary(origin)["emergency_stopped"])
                expect(banner).to_have_count(0)

                # Req 10.3, 10.4: confirm stops paper trading; the banner follows on every page.
                estop.click()
                dialog.get_by_role("button", name="Activate Emergency Stop", exact=True).click()
                expect(banner).to_be_visible()
                expect(banner).to_contain_text("Emergency stop active · Paper trading is halted until cleared.")
                expect(page.get_by_text("Emergency Stop activated.", exact=False)).to_be_visible()
                self.assertTrue(summary(origin)["emergency_stopped"])
                expect(page.locator("#estop-status")).to_have_attribute("role", "status")
                page.get_by_role("link", name="Trading", exact=True).click()
                expect(page.get_by_text("Emergency Stop is active. Clear Emergency Stop before submitting BUY or SELL.")).to_be_visible()
                expect(banner).to_be_visible()
                page.get_by_role("link", name="Portfolio", exact=True).click()
                expect(page.get_by_role("heading", level=1, name="Portfolio", exact=True)).to_be_visible()
                expect(banner).to_be_visible()

            # Restart with the same workspace: the persisted latch shows the banner again.
            with live(root) as (origin, token):
                page.goto(origin + "/#" + token)
                expect(page.get_by_role("heading", level=1, name="Trading", exact=True)).to_be_visible()
                expect(banner).to_be_visible()
                self.assertTrue(summary(origin)["emergency_stopped"])

                # Req 10.5: Clear asks for confirmation (focus on Cancel), then removes the banner.
                banner.get_by_role("button", name="Clear Emergency Stop", exact=True).click()
                expect(dialog.get_by_role("heading", name="Clear Emergency Stop?")).to_be_visible()
                self.assertEqual(page.evaluate(ACTIVE_ELEMENT), "Cancel")
                dialog.get_by_role("button", name="Cancel", exact=True).click()
                expect(banner).to_be_visible()
                self.assertTrue(summary(origin)["emergency_stopped"])
                banner.get_by_role("button", name="Clear Emergency Stop", exact=True).click()
                dialog.get_by_role("button", name="Clear Emergency Stop", exact=True).click()
                expect(banner).to_have_count(0)
                self.assertFalse(summary(origin)["emergency_stopped"])
                self.assertTrue(estop.evaluate("node => document.activeElement === node"))

                # A stop made in another tab reaches this page through the periodic status read.
                other = context.new_page()
                other.on("pageerror", lambda error: errors.append(str(error)))
                other.goto(origin + "/#settings")
                expect(other.get_by_role("heading", level=1, name="Settings", exact=True)).to_be_visible()
                other.get_by_role("button", name="Emergency Stop", exact=True).click()
                other.locator(".dialog").get_by_role("button", name="Activate Emergency Stop", exact=True).click()
                expect(other.locator("#estop-status .estop-banner")).to_be_visible()
                expect(banner).to_be_visible(timeout=15000)
            context.close()
            self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
