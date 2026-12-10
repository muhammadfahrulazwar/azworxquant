"""Browser coverage for the grouped Application_Shell navigation (Requirements 1.1-1.9).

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

SECTIONS = [
    ("Overview", ["Overview"]),
    ("Trading", ["Trading Workstation", "Market Data"]),
    ("Intelligence", ["Intelligence Hub", "AI Research Council", "Forecasting Lab", "Research Orchestrator",
                      "Macro Intelligence", "Economic Calendar & Event Research"]),
    ("Portfolio", ["Portfolio & History"]),
    ("Strategy & Backtesting", ["Strategy Research Lab", "Backtesting Terminal", "Research Workspace",
                                "Experiment History"]),
    ("Data", ["Data Engine Lab"]),
    ("Connections & Settings", ["Connections", "Provider Settings", "Settings", "Security & Admission"]),
]
RESEARCH_LINKS = [
    "Overview", "Research Workspace", "Research Orchestrator", "Strategy Research Lab", "Backtesting Terminal",
    "AI Research Council", "Macro Intelligence", "Economic Calendar & Event Research", "Forecasting Lab",
    "Data Engine Lab", "Market Data", "Experiment History", "Provider Settings", "Security & Admission",
]
NEW_LINKS = {
    "Trading Workstation": "trading", "Intelligence Hub": "intelligence", "Portfolio & History": "portfolio",
    "Connections": "connections", "Settings": "settings",
}
FOCUSED_HEADING = """name => {
    const active = document.activeElement;
    return !!active && active.tagName === 'H1' && active.textContent === name;
}"""


class ApplicationShellBrowserTests(unittest.TestCase):
    def test_grouped_navigation_routing_focus_and_skip_link(self) -> None:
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
            expect(page.get_by_role("heading", name="Overview", exact=True)).to_be_visible()
            self.assertNotIn(token, page.url)
            self.assertEqual(page.evaluate("location.hash"), "#overview")

            # Req 1.8: the skip link is the first focusable element and focuses the main region.
            page.keyboard.press("Tab")
            self.assertEqual(page.evaluate("document.activeElement.textContent"), "Skip to main content")
            page.keyboard.press("Enter")
            self.assertEqual(page.evaluate("document.activeElement.id"), "content")
            self.assertEqual(page.evaluate("location.hash"), "#overview")
            expect(page.get_by_role("heading", name="Overview", exact=True)).to_be_visible()

            # Req 1.1: seven visible sections, each a named group holding its links in order.
            nav = page.locator("#navigation")
            titles = nav.locator(".nav-section-title")
            self.assertEqual(titles.all_text_contents(), [title for title, _ in SECTIONS])
            sections = nav.locator(".nav-section")
            expect(sections).to_have_count(len(SECTIONS))
            for index, (title, links) in enumerate(SECTIONS):
                expect(titles.nth(index)).to_be_visible()
                section = sections.nth(index)
                expect(section.locator(".nav-section-title")).to_have_text(title)
                names = section.locator("a[data-page]").evaluate_all("links => links.map(a => a.textContent)")
                self.assertEqual(names, links, title)
            # Section titles are neither headings nor accessible names, so heading and
            # label lookups ("Overview", "Strategy") stay unambiguous.
            expect(nav.get_by_role("heading")).to_have_count(0)
            expect(nav.locator("[aria-label], [aria-labelledby]")).to_have_count(0)

            # Req 1.2: every entry is a link with a visible text label and a decorative SVG icon.
            entries = nav.locator("a[data-page]").evaluate_all("""links => links.map(a => ({
                label: a.querySelector(':scope > span') ? a.querySelector(':scope > span').textContent : '',
                visible: a.getBoundingClientRect().width > 0 && a.getBoundingClientRect().height > 0,
                svgs: a.querySelectorAll('svg').length,
                hidden: a.querySelectorAll('svg[aria-hidden="true"]').length,
                href: a.getAttribute('href'), page: a.dataset.page}))""")
            self.assertEqual(len(entries), 19)
            for entry in entries:
                self.assertTrue(entry["label"].strip(), entry)
                self.assertTrue(entry["visible"], entry)
                self.assertEqual((entry["svgs"], entry["hidden"]), (1, 1), entry)
                self.assertEqual(entry["href"], "#" + entry["page"], entry)

            # Req 1.3 and 1.4: existing names unchanged, new links present, each exactly once.
            for name in RESEARCH_LINKS + list(NEW_LINKS):
                expect(page.get_by_role("link", name=name, exact=True)).to_have_count(1)

            # Req 1.5, 1.7, 1.9: hash, aria-current on one link, top-bar title, heading focus.
            current = nav.locator('[aria-current="page"]')
            for name, page_id in [("Security & Admission", "security"), *NEW_LINKS.items(), ("Overview", "overview")]:
                page.get_by_role("link", name=name, exact=True).click()
                expect(page.get_by_role("heading", level=1, name=name, exact=True)).to_be_visible()
                self.assertEqual(page.evaluate("location.hash"), "#" + page_id)
                expect(current).to_have_count(1)
                expect(current).to_have_attribute("data-page", page_id)
                expect(page.locator("#breadcrumb")).to_have_text(name)
                page.wait_for_function(FOCUSED_HEADING, arg=name)
                # Every new page now has a real view; none shows the assembling placeholder.
                if page_id in NEW_LINKS.values():
                    expect(page.get_by_text("is being assembled. No data is shown", exact=False)).to_have_count(0)

            # Hash routing: an edited hash opens the page; an unknown hash changes nothing.
            page.evaluate("location.hash = '#portfolio'")
            expect(page.get_by_role("heading", level=1, name="Portfolio & History", exact=True)).to_be_visible()
            expect(current).to_have_attribute("data-page", "portfolio")
            page.evaluate("location.hash = '#content'")
            page.wait_for_timeout(200)
            expect(page.get_by_role("heading", level=1, name="Portfolio & History", exact=True)).to_be_visible()
            expect(current).to_have_attribute("data-page", "portfolio")

            # Req 1.6: a deep link opens its page in an authenticated session (cookie shared by the context).
            deep = context.new_page()
            deep.on("pageerror", lambda error: errors.append(str(error)))
            deep.goto(origin + "/#security")
            expect(deep.get_by_role("heading", level=1, name="Security & Admission", exact=True)).to_be_visible()
            expect(deep.locator('#navigation [aria-current="page"]')).to_have_attribute("data-page", "security")
            expect(deep.locator("#breadcrumb")).to_have_text("Security & Admission")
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
            expect(page.get_by_role("heading", level=1, name="Overview", exact=True)).to_be_visible()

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
            self.assertGreater(len(sizes), 19)
            for size in sizes:
                # Transformed Chromium rectangles can differ by a few floating-point ULPs.
                self.assertGreaterEqual(size["width"], 44 - 0.0001, size)
                self.assertGreaterEqual(size["height"], 44 - 0.0001, size)

            # Link selection navigates, closes the overlay and focuses the new heading.
            page.get_by_role("link", name="Forecasting Lab", exact=True).click()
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
            expect(link).to_have_count(19)
            for index in range(19):
                expect(link.nth(index)).to_be_visible()
            context.close()
            self.assertEqual(errors, [])

    def test_environment_badges(self) -> None:
        """Req 3.4 and 2.9: persistent paper/live badges with icon and text on every view."""
        require_terminal()
        if find_spec("playwright") is None:
            if os.environ.get("AQ_REQUIRE_BROWSER") == "1":
                self.fail("mandatory browser dependencies unavailable")
            self.skipTest("browser dependencies unavailable")
        from playwright.sync_api import expect, sync_playwright

        options = {"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.environ.get("AQ_PLAYWRIGHT_CHANNEL") else {}
        with TemporaryDirectory() as tmp, live(Path(tmp)) as (origin, token), sync_playwright() as playwright, \
                playwright.chromium.launch(**options) as browser:
            errors: list[str] = []

            def expect_badges(page) -> None:
                bar = page.locator("#env-badges")
                for env, text in (("paper", "Paper trading only"), ("live", "Live execution disabled")):
                    item = bar.locator(f'[data-env="{env}"]')
                    expect(item).to_have_count(1)
                    expect(item).to_be_visible()
                    expect(item).to_have_text(text)
                    # Decorative icon plus text, so color is never the only cue.
                    expect(item.locator('svg[aria-hidden="true"]')).to_have_count(1)
                    expect(bar.get_by_text(text, exact=True)).to_be_visible()
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))

            # Login view: both badges shown, no data-derived AI status without a session.
            login = browser.new_context(viewport={"width": 1440, "height": 1000}).new_page()
            login.on("pageerror", lambda error: errors.append(str(error)))
            login.goto(origin + "/")
            expect(login.get_by_role("heading", name="Unlock local session")).to_be_visible()
            expect_badges(login)
            expect(login.locator('#env-badges [data-env="ai"]')).to_have_count(0)
            login.set_viewport_size({"width": 390, "height": 844})
            expect_badges(login)
            login.context.close()

            context = browser.new_context(viewport={"width": 1440, "height": 1000})
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin + "/#" + token)
            expect(page.get_by_role("heading", level=1, name="Overview", exact=True)).to_be_visible()
            expect_badges(page)
            # The AI status is read from the backend; this terminal has no external gateway.
            ai = page.locator('#env-badges [data-env="ai"]')
            expect(ai).to_have_text("AI: offline")
            expect(ai.locator('svg[aria-hidden="true"]')).to_have_count(1)

            page.get_by_role("link", name="Trading Workstation", exact=True).click()
            expect(page.get_by_role("heading", level=1, name="Trading Workstation", exact=True)).to_be_visible()
            expect_badges(page)

            for name in ("Trading Workstation", "Overview"):
                page.set_viewport_size({"width": 390, "height": 844})
                if name == "Overview":
                    page.evaluate("location.hash = '#overview'")
                expect(page.get_by_role("heading", level=1, name=name, exact=True)).to_be_visible()
                expect_badges(page)
            context.close()
            self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
