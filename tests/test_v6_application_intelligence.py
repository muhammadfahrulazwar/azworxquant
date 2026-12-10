"""Intelligence Hub page: Council roles, token usage, configured limits, research
memory/experiments, combined decision history, and the matched-origin forecast
comparison (task 11 of the application-completion spec, Requirements 12.1, 12.2,
12.5, 12.6, 12.7, 12.8, 12.9).

The browser coverage reuses the live terminal + Playwright harness from
test_v6_mission18 and skips when a browser is unavailable unless
AQ_REQUIRE_BROWSER=1 forces a hard failure. The Intelligence Hub uses no charts,
so the verified chart bundle is not required. An API-level test exercises the
read-only endpoints the page depends on and always runs when the terminal
dependencies are installed.
"""

from importlib.util import find_spec
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_v6_mission18 import open_context, Client, live, require_terminal


# The six Intelligence navigation links the Intelligence Hub groups (Req 12.1).
INTELLIGENCE_LINKS = (
    "Summary", "AI Research Council", "Forecasting Lab",
    "Research Orchestrator", "Macro Intelligence", "Economic Calendar & Event Research",
)


class IntelligenceHubApiTests(unittest.TestCase):
    def test_usage_empty_and_provider_limits_present(self):
        """On a fresh workspace the usage ledger is empty while /providers still
        reports configured profile limits (Requirements 12.4, 12.5)."""
        require_terminal()
        with TemporaryDirectory() as temp, live(Path(temp)) as (origin, token):
            client = Client(origin)
            client.login(token)

            status, usage = client.call("/providers/usage")
            self.assertEqual(status, 200, usage)
            self.assertEqual(usage["status"], "empty", usage)
            self.assertEqual(usage["providers"], [], usage)

            status, providers = client.call("/providers")
            self.assertEqual(status, 200, providers)
            data = providers["data"]
            self.assertIn(data["terminal_inference"], ("offline-only", "configured-external"))
            self.assertTrue(data["profiles"], data)
            # Every configured profile exposes request/token/spend ceilings (Req 12.5).
            for profile in data["profiles"]:
                for field in ("requests", "tokens", "spend_nano_usd"):
                    self.assertIn(field, profile["limits"], profile)


class IntelligenceHubBrowserTests(unittest.TestCase):
    def _browser_available(self):
        if find_spec("playwright") is None:
            if os.getenv("AQ_REQUIRE_BROWSER") == "1":
                self.fail("Playwright is required")
            self.skipTest("Playwright is required")

    def test_intelligence_hub_empty_states_and_navigation(self):
        require_terminal()
        self._browser_available()
        from playwright.sync_api import expect, sync_playwright

        launch = {"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.getenv("AQ_PLAYWRIGHT_CHANNEL") else {}
        if os.getenv("AQ_OVERVIEW_BROWSER_EXECUTABLE"):
            launch = {"executable_path": os.environ["AQ_OVERVIEW_BROWSER_EXECUTABLE"]}

        with TemporaryDirectory() as temp, live(Path(temp)) as (origin, token), \
                sync_playwright() as p, p.chromium.launch(**launch) as browser:
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin + "/#" + token)

            page.get_by_role("link", name="Intelligence", exact=True).click()
            # Contextual links group the Intelligence workflows.
            for name in INTELLIGENCE_LINKS:
                expect(page.locator("#context-navigation").get_by_title(name, exact=True)).to_be_visible()

            expect(page.get_by_role("heading", name="Intelligence", exact=True, level=1)).to_be_visible()

            # Council roles empty state links to the AI Research Council page (Req 12.2).
            council = page.locator(".panel").filter(
                has=page.get_by_role("heading", name="Research Council", exact=True))
            expect(council.get_by_role("button", name="Open AI Research Council", exact=True)).to_be_visible(
                timeout=15000)

            # Token consumption empty state (Requirement 12.5).
            page.locator("summary", has_text="Gateway usage and limits").click()
            usage = page.locator(".panel").filter(
                has=page.get_by_role("heading", name="AI token consumption", exact=True))
            expect(usage.get_by_text("No AI usage recorded yet.", exact=False)).to_be_visible()

            # Configured provider limits render from /api/v1/providers (Requirement 12.5).
            limits = page.locator(".panel").filter(
                has=page.get_by_role("heading", name="Configured provider limits", exact=True))
            expect(limits.get_by_role("columnheader", name="Max tokens", exact=True)).to_be_visible()

            # Research memory/experiments empty state links to the Research Orchestrator (Req 12.6).
            experiments = page.locator(".panel").filter(
                has=page.get_by_role("heading", name="Research memory and experiments", exact=True))
            expect(experiments.get_by_role("button", name="Open Research Orchestrator", exact=True)).to_be_visible()

            # Combined decision history empty state on a fresh workspace (Requirement 12.7).
            decisions = page.locator(".panel").filter(
                has=page.get_by_role("heading", name="Decision history", exact=True))
            expect(decisions.get_by_text("No decisions yet.", exact=False)).to_be_visible()

            # The forecast comparison renders a table or an empty/error state without
            # fabricating a row and without a page error (Requirement 12.8).
            forecast = page.locator(".panel").filter(
                has=page.get_by_role("heading", name="Matched-origin forecast comparison", exact=True))
            table_heading = forecast.get_by_role("columnheader", name="MAE", exact=True)
            settled_state = forecast.locator(".state-block:not(.state-loading), .empty-state")
            expect(table_heading.or_(settled_state).first).to_be_visible(timeout=15000)
            if table_heading.is_visible():
                # Built-in statistical baselines are labelled deterministic (Req 12.9).
                expect(forecast.get_by_role("columnheader", name="Execution", exact=True)).to_be_visible()
                expect(forecast.locator(".badge", has_text="Deterministic").first).to_be_visible()

            # The gateway-wide session ceiling is listed with the profile limits (Req 12.5).
            expect(limits.get_by_role("cell", name="Session (all providers)", exact=True)).to_be_visible()

            # One deterministic runner step appears in the combined decision history,
            # labelled with its source and Deterministic mode (Requirements 12.7, 12.9).
            status = page.evaluate("""() => fetch('/api/trading/autonomous/step', {method: 'POST',
                headers: {'Content-Type': 'application/json', 'X-AQ-Local': '1'}, body: '{}'})
                .then(r => r.status)""")
            self.assertEqual(status, 200)
            open_context(page, "Intelligence", "Research Overview")
            page.get_by_role("link", name="Intelligence", exact=True).click()
            decisions = page.locator(".panel").filter(
                has=page.get_by_role("heading", name="Decision history", exact=True))
            decisions.locator("summary", has_text="Full decision history").click()
            row = decisions.get_by_role("row").filter(has_text="Runner")
            expect(row.first).to_be_visible(timeout=15000)
            expect(row.first.locator(".badge", has_text="Deterministic")).to_be_visible()
            expect(decisions.get_by_role("columnheader", name="Mode", exact=True)).to_be_visible()

            self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
