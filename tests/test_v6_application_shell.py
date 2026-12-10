"""Browser coverage for the four-destination application shell.

Runs against the live loopback terminal from ``test_v6_mission18.live``. Playwright is
optional unless ``AQ_REQUIRE_BROWSER=1``; ``AQ_PLAYWRIGHT_CHANNEL`` selects the browser
channel (for example ``msedge``).
"""

from __future__ import annotations

from importlib.util import find_spec
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_v6_mission18 import live, require_terminal

DESTINATIONS = {"Trading": "trading", "Intelligence": "intelligence", "Portfolio": "portfolio",
                "Settings": "settings"}
CONTEXT_ROUTES = {
    "trading": {"Market Data": "market-data"},
    "intelligence": {
        "AI Research Council": "council", "Macro Intelligence": "macro",
        "Economic Calendar & Event Research": "economic-events", "Forecasting Lab": "forecasting",
        "Research Orchestrator": "orchestrator", "Strategy Research Lab": "strategy-lab",
        "Backtesting Terminal": "backtesting", "Experiment History": "history", "Research Workspace": "workspace",
        "Data Engine Lab": "data-engine", "Research Overview": "overview",
    },
    "settings": {"Connections": "connections", "Provider Settings": "providers",
                 "Risk management": "risk", "Diagnostics": "diagnostics", "Security & Admission": "security"},
}
FOCUSED_HEADING = """name => {
    const active = document.activeElement;
    return !!active && active.tagName === 'H1' && active.textContent === name;
}"""


class ApplicationShellBrowserTests(unittest.TestCase):
    def test_primary_navigation_routing_focus_and_skip_link(self) -> None:
        require_terminal()
        if find_spec("playwright") is None:
            if os.environ.get("AQ_REQUIRE_BROWSER") == "1":
                self.fail("mandatory browser dependencies unavailable")
            self.skipTest("browser dependencies unavailable")
        from playwright.sync_api import expect, sync_playwright

        options = {"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.environ.get("AQ_PLAYWRIGHT_CHANNEL") else {}
        with TemporaryDirectory() as tmp, live(Path(tmp)) as (origin, token), sync_playwright() as playwright, \
                playwright.chromium.launch(**options) as browser:
            context = browser.new_context(viewport={"width": 1440, "height": 1000})
            page = context.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin + "/#" + token)
            expect(page.get_by_role("heading", name="Trading", exact=True)).to_be_visible()
            self.assertNotIn(token, page.url)
            self.assertEqual(page.evaluate("location.hash"), "#trading")

            # Req 1.8: the skip link is the first focusable element and focuses the main region.
            page.keyboard.press("Tab")
            self.assertEqual(page.evaluate("document.activeElement.textContent"), "Skip to main content")
            page.keyboard.press("Enter")
            self.assertEqual(page.evaluate("document.activeElement.id"), "content")
            self.assertEqual(page.evaluate("location.hash"), "#trading")
            expect(page.get_by_role("heading", name="Trading", exact=True)).to_be_visible()

            nav = page.locator("#navigation")
            expect(nav.get_by_role("link")).to_have_text(list(DESTINATIONS))
            current = nav.locator('[aria-current="page"]')
            for name, page_id in DESTINATIONS.items():
                nav.get_by_role("link", name=name, exact=True).click()
                expect(page.get_by_role("heading", level=1, name=name, exact=True)).to_be_visible()
                self.assertEqual(page.evaluate("location.hash"), "#" + page_id)
                expect(current).to_have_count(1)
                expect(current).to_have_attribute("data-page", page_id)
                expect(page.locator("#breadcrumb")).to_have_text(name)
                page.wait_for_function(FOCUSED_HEADING, arg=name)
                for label, route in CONTEXT_ROUTES.get(page_id, {}).items():
                    link = page.locator("#context-navigation").get_by_title(label, exact=True)
                    expect(link).to_have_attribute("href", "#" + route)

            collapse = page.get_by_role("button", name="Collapse sidebar")
            collapse.click()
            expect(page.get_by_role("button", name="Expand sidebar")).to_have_attribute("aria-expanded", "false")
            expect(nav.get_by_role("link", name="Trading")).to_be_visible()
            page.get_by_role("button", name="Expand sidebar").click()
            expect(collapse).to_have_attribute("aria-expanded", "true")

            # Hash routing: an edited hash opens the page; an unknown hash changes nothing.
            page.evaluate("location.hash = '#portfolio'")
            expect(page.get_by_role("heading", level=1, name="Portfolio", exact=True)).to_be_visible()
            expect(current).to_have_attribute("data-page", "portfolio")
            page.evaluate("location.hash = '#content'")
            page.wait_for_timeout(200)
            expect(page.get_by_role("heading", level=1, name="Portfolio", exact=True)).to_be_visible()
            expect(current).to_have_attribute("data-page", "portfolio")

            # Req 1.6: a deep link opens its page in an authenticated session (cookie shared by the context).
            deep = context.new_page()
            deep.on("pageerror", lambda error: errors.append(str(error)))
            deep.goto(origin + "/#security")
            expect(deep.get_by_role("heading", level=1, name="Security & Admission", exact=True)).to_be_visible()
            expect(deep.locator('#navigation [aria-current="page"]')).to_have_attribute("data-page", "settings")
            expect(deep.locator("#breadcrumb")).to_have_text("Settings")
            self.assertEqual(deep.evaluate("location.hash"), "#security")
            context.close()
            self.assertEqual(errors, [])

    def test_mobile_overlay_navigation(self) -> None:
        """Req 1.10 and 18.1: at 390px the sidebar becomes a menu-button overlay."""
        require_terminal()
        if find_spec("playwright") is None:
            if os.environ.get("AQ_REQUIRE_BROWSER") == "1":
                self.fail("mandatory browser dependencies unavailable")
            self.skipTest("browser dependencies unavailable")
        from playwright.sync_api import expect, sync_playwright

        options = {"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.environ.get("AQ_PLAYWRIGHT_CHANNEL") else {}
        with TemporaryDirectory() as tmp, live(Path(tmp)) as (origin, token), sync_playwright() as playwright, \
                playwright.chromium.launch(**options) as browser:
            context = browser.new_context(viewport={"width": 390, "height": 844})
            page = context.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin + "/#" + token)
            expect(page.get_by_role("heading", level=1, name="Trading", exact=True)).to_be_visible()

            menu = page.get_by_role("button", name="Open navigation")
            close = page.get_by_role("button", name="Close navigation")
            scrim = page.locator(".nav-scrim")
            link = page.locator("#navigation a[data-page]")
            in_sidebar = "document.getElementById('sidebar').contains(document.activeElement)"

            def open_menu() -> None:
                menu.click()
                expect(menu).to_have_attribute("aria-expanded", "true")
                expect(link.first).to_be_visible()
                self.assertTrue(page.evaluate(in_sidebar))

            def expect_closed() -> None:
                expect(menu).to_have_attribute("aria-expanded", "false")
                expect(link.first).to_be_hidden()
                expect(page.locator("html.nav-open")).to_have_count(0)

            # Closed by default: menu visible, navigation links hidden, no horizontal scroll.
            expect(menu).to_be_visible()
            expect(menu).to_have_attribute("aria-controls", "sidebar")
            expect_closed()
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))

            # Escape closes and returns focus to the menu button.
            open_menu()
            page.keyboard.press("Escape")
            expect_closed()
            self.assertTrue(menu.evaluate("button => document.activeElement === button"))

            # Scrim click (outside the sidebar panel) and the close button both close it.
            open_menu()
            scrim.click(position={"x": 380, "y": 420})
            expect_closed()
            open_menu()
            close.click()
            expect_closed()
            self.assertTrue(menu.evaluate("button => document.activeElement === button"))

            # Tab and Shift+Tab cycle inside the open overlay.
            open_menu()
            count = page.locator("#sidebar a[href], #sidebar button").count()
            for key in ["Tab"] * (count + 2) + ["Shift+Tab"] * (count + 2):
                page.keyboard.press(key)
                self.assertTrue(page.evaluate(in_sidebar), key)

            # Every visible top-bar and overlay target is at least 44 by 44 CSS pixels.
            sizes = page.evaluate("""() => [...document.querySelectorAll(
                    '.top a, .top button, .top select, .top input, #sidebar a, #sidebar button')]
                .filter(node => node.getClientRects().length > 0)
                .map(node => { const box = node.getBoundingClientRect();
                    return {name: node.textContent.trim() || node.getAttribute('aria-label'),
                            width: box.width, height: box.height}; })""")
            self.assertGreaterEqual(len(sizes), 7)
            for size in sizes:
                # Transformed Chromium rectangles can differ by a few floating-point ULPs.
                self.assertGreaterEqual(size["width"], 44 - 0.0001, size)
                self.assertGreaterEqual(size["height"], 44 - 0.0001, size)

            # Link selection navigates, closes the overlay and focuses the new heading.
            page.get_by_role("link", name="Intelligence", exact=True).click()
            expect_closed()
            page.get_by_role("link", name="Forecasts", exact=True).click()
            expect(page.get_by_role("heading", level=1, name="Forecasting Lab", exact=True)).to_be_visible()
            expect_closed()
            page.wait_for_function(FOCUSED_HEADING, arg="Forecasting Lab")
            self.assertEqual(page.evaluate("location.hash"), "#forecasting")
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))

            # Growing past 760px while open resets the overlay; the desktop sidebar is shown.
            open_menu()
            page.set_viewport_size({"width": 1280, "height": 900})
            expect(page.locator("html.nav-open")).to_have_count(0)
            expect(menu).to_be_hidden()
            # Hidden controls leave the accessibility tree, so read the state by selector.
            expect(page.locator(".menu-button")).to_have_attribute("aria-expanded", "false")
            expect(close).to_be_hidden()
            expect(link).to_have_count(4)
            for index in range(4):
                expect(link.nth(index)).to_be_visible()
            context.close()
            self.assertEqual(errors, [])

    def test_persistent_account_mode(self) -> None:
        require_terminal()
        if find_spec("playwright") is None:
            if os.environ.get("AQ_REQUIRE_BROWSER") == "1":
                self.fail("mandatory browser dependencies unavailable")
            self.skipTest("browser dependencies unavailable")
        from playwright.sync_api import expect, sync_playwright

        channel = os.environ.get("AQ_PLAYWRIGHT_CHANNEL")
        options = {"channel": channel} if channel else {}
        with TemporaryDirectory() as tmp, live(Path(tmp)) as (origin, token), sync_playwright() as playwright, \
                playwright.chromium.launch(**options) as browser:
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.goto(origin + "/#" + token)
            for name, route in DESTINATIONS.items():
                page.evaluate("id => { location.hash = '#' + id; }", route)
                expect(page.get_by_role("heading", name=name, exact=True, level=1)).to_be_visible()
                expect(page.locator("#env-badges").get_by_text("Paper account", exact=True)).to_have_count(1)
                expect(page.get_by_role("button", name="Emergency Stop", exact=True)).to_be_visible()
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            expect(page.locator('#env-badges [data-env="live"]')).to_have_count(0)


if __name__ == "__main__":
    unittest.main()
