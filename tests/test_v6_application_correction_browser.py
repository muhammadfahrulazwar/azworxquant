"""Mission 01 acceptance on the running local paper terminal."""
from contextlib import contextmanager
from importlib.util import find_spec
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from azworxquant.v6.terminal_jobs import WALL_LIMIT
from test_v6_mission18 import live, require_terminal


class ApplicationCorrectionBrowserTests(unittest.TestCase):
    @contextmanager
    def browser_page(self, *, width=1440):
        require_terminal()
        if find_spec("playwright") is None:
            if os.getenv("AQ_REQUIRE_BROWSER") == "1":
                self.fail("mandatory browser dependencies unavailable")
            self.skipTest("browser dependencies unavailable")
        from playwright.sync_api import expect, sync_playwright

        channel = os.getenv("AQ_PLAYWRIGHT_CHANNEL")
        options = {"channel": channel} if channel else {}
        with TemporaryDirectory() as temp, live(Path(temp)) as (origin, token), \
                sync_playwright() as playwright, playwright.chromium.launch(**options) as browser:
            page = browser.new_page(viewport={"width": width, "height": 1000})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"{origin}/#{token}")
            expect(page.locator("#content h1")).to_have_text("Trading")
            yield page, origin, expect
            self.assertEqual(errors, [])

    def test_ev01_distinct_chart_quote_and_ticket_context(self):
        with self.browser_page() as (page, _, expect):
            chart = page.get_by_role("region", name="Price chart")
            summary = chart.locator(".chart-summary")
            expect(summary).to_contain_text("Historical synthetic Strategy Lab fixture")
            expect(summary).to_contain_text("not a live quote")
            ticket = page.get_by_role("region", name="Order ticket")
            expect(ticket).to_contain_text("Default synthetic paper ticket reference")
            expect(ticket).to_contain_text("not a timestamped market quote")
            row = page.locator(".watch-row", has_text="XAU/USD")
            expect(row).to_contain_text("Synthetic quote · not live")
            metadata = row.locator(".watch-meta").inner_text()
            source = re.search(r"Source ([^·]+?) ·", metadata).group(1)
            timestamp = re.search(r"Quote time (.+ UTC)", metadata).group(1)
            row.click()
            quote = ticket.get_by_text("Paper reference prefilled from the XAU/USD watchlist quote", exact=False)
            expect(quote).to_contain_text(f"source {source} · quote time {timestamp}")
            expect(quote.locator("[data-provenance=SYNTHETIC]")).to_be_visible()
            ticket.get_by_label("Price", exact=True).fill("2649")
            expect(ticket).to_contain_text("Operator-entered paper reference")
            expect(quote).to_have_count(0)
            expect(ticket.locator("[data-provenance=SYNTHETIC]")).to_have_count(0)

    def test_ev03_history_refresh_and_deep_link(self):
        with self.browser_page() as (page, origin, expect):
            heading = page.locator("#content h1")
            page.get_by_role("link", name="Settings", exact=True).click()
            expect(heading).to_have_text("Settings")
            expect(heading).to_be_focused()
            page.get_by_role("link", name="Risk management", exact=True).click()
            expect(page).to_have_url(origin + "/#risk")
            page.get_by_role("link", name="Risk management", exact=True).click()
            page.go_back()
            expect(heading).to_have_text("Settings")
            page.go_back()
            expect(heading).to_have_text("Trading")
            page.go_forward()
            expect(heading).to_have_text("Settings")
            page.go_forward()
            expect(page).to_have_url(origin + "/#risk")
            expect(page.locator("#settings-risk")).to_be_visible()
            page.reload()
            expect(page.locator("#settings-risk")).to_be_visible()
            page.goto(origin + "/#diagnostics")
            expect(page.locator("#settings-diagnostics")).to_be_visible()

    def test_ev04_mobile_intelligence_links_wrap_and_support_keyboard(self):
        with self.browser_page(width=390) as (page, origin, expect):
            page.goto(origin + "/#intelligence")
            nav = page.get_by_role("navigation", name="Intelligence sections")
            links = nav.get_by_role("link")
            expect(links).to_have_count(12)
            for width in (390, 320):
                page.set_viewport_size({"width": width, "height": 844})
                self.assertTrue(nav.evaluate("""node => node.scrollWidth <= node.clientWidth &&
                    [...node.querySelectorAll('a')].every(a => {
                        const box = a.getBoundingClientRect();
                        return box.width > 0 && box.left >= 0 && box.right <= innerWidth;
                    })"""), f"Intelligence navigation overflows at {width}px")
            end = links.last
            end.focus()
            expect(end).to_be_focused()
            page.keyboard.press("Enter")
            expect(page).to_have_url(origin + "/#overview")
            expect(page.locator("#content h1")).to_be_focused()

    def test_ev05_exhaustion_blocks_background_control_but_preserves_single_steps(self):
        with self.browser_page() as (page, origin, expect):
            def capped_status(route):
                response = route.fetch()
                route.fulfill(response=response, json={
                    **response.json(), "ticks_processed": 1000, "max_ticks": 1000, "tick_budget_exhausted": True,
                })

            def ready_ai(route):
                response = route.fetch()
                route.fulfill(response=response, json={
                    **response.json(), "attempt_available": True, "connected": True, "free_only": True,
                })

            page.route("**/api/trading/autonomous/status", capped_status)
            page.route("**/api/trading/ai-status", ready_ai)
            starts = []
            page.on("request", lambda request: starts.append(request) if
                    request.url == origin + "/api/trading/autonomous/start" else None)
            page.reload()
            panel = page.get_by_role("region", name="Bot controls")
            expect(panel).to_contain_text("Deterministic runner tick budget exhausted.")
            start = panel.get_by_role("button", name="Start Runner")
            expect(start).to_be_disabled()
            expect(panel.get_by_role("button", name="Deterministic Step")).to_be_enabled()
            expect(page.get_by_text("Runner started.", exact=True)).to_have_count(0)
            panel.locator("summary", has_text="Bot settings and history").click()
            decision = panel.get_by_label("Decision source")
            decision.select_option("ai")
            expect(start).to_be_enabled()
            decision.select_option("deterministic")
            expect(start).to_be_disabled()
            self.assertEqual(starts, [])

    def test_ev06_workflow_options_match_job_validation(self):
        with self.browser_page() as (page, origin, expect):
            page.goto(origin + "/#workspace")
            dataset = page.get_by_role("combobox", name="Dataset", exact=True)
            workflow = page.get_by_role("combobox", name="Workflow", exact=True)
            strategy = page.get_by_role("combobox", name="Strategy", exact=True)
            engine = page.get_by_role("combobox", name="Engine", exact=True)
            expect(dataset).to_have_value("xauusd-fixture")
            expect(dataset.locator("option")).to_have_count(1)
            workflow.select_option("backtest")
            for value in ("S0", "S1", "S2"):
                expect(strategy.locator(f'option[value="{value}"]')).to_be_enabled()
            for value in ("S0", "S1"):
                strategy.select_option(value)
                engine.select_option("nautilus")
                expect(engine).to_have_value("nautilus")
            strategy.select_option("S2")
            expect(engine).to_have_value("stdlib-reference")
            expect(engine.locator('option[value="nautilus"]')).to_be_disabled()
            workflow.select_option("council")
            expect(strategy).to_have_value("S1")
            for value in ("S0", "S2"):
                expect(strategy.locator(f'option[value="{value}"]')).to_be_disabled()
            engine.select_option("nautilus")
            workflow.select_option("forecast")
            expect(strategy).to_have_value("S1")
            expect(engine).to_have_value("stdlib-reference")
            expect(engine.locator('option[value="nautilus"]')).to_be_disabled()
            for value in ("S0", "S2"):
                expect(strategy.locator(f'option[value="{value}"]')).to_be_disabled()
            workflow.select_option("backtest")
            expect(strategy.locator('option[value="S2"]')).to_be_enabled()
            expect(engine.locator('option[value="nautilus"]')).to_be_enabled()

            for kind, strategy_value, engine_value, expected in (
                ("backtest", "S2", "nautilus", "unsupported_engine_strategy"),
                ("council", "S0", "stdlib-reference", "unsupported_council_strategy"),
                ("forecast", "S1", "nautilus", "unsupported_forecast_configuration"),
            ):
                response = page.request.post(origin + "/api/v1/jobs", headers={"Origin": origin, "X-AQ-Local": "1"},
                                             data={"kind": kind, "dataset": "xauusd-fixture",
                                                   "strategy": strategy_value, "engine": engine_value})
                self.assertEqual(response.status, 409)
                self.assertEqual(response.json()["error"], expected)
            strategy.select_option("S2")
            with page.expect_response(lambda response: response.url == origin + "/api/v1/jobs" and
                                      response.request.method == "POST") as submitted:
                page.get_by_role("button", name="Start synthetic job").click()
            self.assertEqual(submitted.value.status, 202)
            self.assertEqual(submitted.value.json()["job"]["spec"], {
                "kind": "backtest", "dataset": "xauusd-fixture",
                "strategy": "S2", "engine": "stdlib-reference",
            })
            # Wait for the worker to release its files before the live fixture tears down.
            expect(page.get_by_role("button", name="Load verified result")).to_be_visible(
                timeout=(WALL_LIMIT + 5) * 1000,
            )
