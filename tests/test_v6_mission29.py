"""One-click research overview, verified trial projection and persistence."""

from importlib.util import find_spec
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_v6_mission18 import Client, live, poll, require_terminal


class ResearchOverviewTests(unittest.TestCase):
    def test_completed_session_exposes_only_verified_base_validation(self):
        require_terminal()
        if find_spec("networkx") is None:
            self.skipTest("optional intelligence dependency unavailable")
        with TemporaryDirectory() as temp, live(Path(temp)) as (origin, token):
            client = Client(origin)
            client.login(token)
            status, job = client.call("/orchestrator", {
                "dataset": "strategy-lab-aligned-v2", "mode": "deterministic",
                "max_cycles": 1, "experiment_budget": 1, "wall_seconds": 30,
            })
            self.assertEqual(status, 202)
            result = poll(lambda: client.call("/orchestrator/" + job["id"])[1],
                          lambda data: data["job"]["state"] in ("completed", "failed"), timeout=40)
            self.assertEqual(result["job"]["state"], "completed", result)
            latest = result["latest_validation"]
            self.assertEqual(latest["scope"], "synthetic-exploratory-validation")
            self.assertEqual(latest["cycle"], 1)
            self.assertEqual({trial["spec"]["strategy"] for trial in latest["trials"]}, {"S0", "S1", "S2", "S3"})
            self.assertTrue(all(trial["spec"]["partition"] == "validation"
                                and trial["spec"]["scenario"] == "base"
                                and trial["spec"]["manifest_sha256"] == latest["batch"] for trial in latest["trials"]))
            self.assertTrue(all("win_rate" in trial["outcome"]["metrics"] for trial in latest["trials"]))
            self.assertEqual(result["broker_accounting"], [])
            self.assertEqual(client.call("/orchestrator/" + job["id"])[1]["latest_validation"], latest)

    def test_overview_one_click_and_reload(self):
        require_terminal()
        bundle, license_file = (os.getenv(key) for key in ("AQ_LIGHTWEIGHT_BUNDLE", "AQ_LIGHTWEIGHT_LICENSE"))
        if not bundle or not license_file or find_spec("playwright") is None:
            if os.getenv("AQ_REQUIRE_BROWSER") == "1":
                self.fail("Playwright and verified chart assets required")
            self.skipTest("Playwright and verified chart assets required")
        from playwright.sync_api import expect, sync_playwright

        launch = {"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.getenv("AQ_PLAYWRIGHT_CHANNEL") else {}
        if os.getenv("AQ_M29_BROWSER_EXECUTABLE"):
            launch = {"executable_path": os.environ["AQ_M29_BROWSER_EXECUTABLE"]}
        with TemporaryDirectory() as temp, live(Path(temp), ("--bundle", bundle, "--license", license_file)) as (
            origin, token
        ), sync_playwright() as p, p.chromium.launch(**launch) as browser:
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin + "/#" + token)
            expect(page.get_by_text("No authorized BTC/USDT archive", exact=False)).to_be_visible()
            # Both navigation entry points appear once Overview has finished loading.
            # Select by accessible role and exact name, not a substring shared by the button.
            provider_link = page.get_by_role("link", name="Provider Settings", exact=True)
            provider_shortcut = page.get_by_role("button", name="AI provider settings", exact=True)
            expect(provider_link).to_be_visible()
            expect(provider_shortcut).to_be_visible()
            provider_link.click()
            expect(page.get_by_role("heading", name="Provider Settings", exact=True)).to_be_visible()
            page.get_by_role("link", name="Overview", exact=True).click()
            expect(provider_shortcut).to_be_visible()
            provider_shortcut.click()
            expect(page.get_by_role("heading", name="Provider Settings", exact=True)).to_be_visible()
            page.get_by_role("link", name="Overview", exact=True).click()
            page.get_by_role("button", name="Run complete research preview").click()
            expect(page.get_by_role("heading", name="Simulated trades and equity")).to_be_visible(timeout=45000)
            expect(page.get_by_role("heading", name="Simulated strategy results")).to_be_visible()
            expect(page.get_by_role("heading", name="Matched forecast results")).to_be_visible()
            expect(page.get_by_role("cell", name="MacroAnalyst", exact=True)).to_be_visible()
            expect(page.locator(".card").filter(has=page.get_by_role("heading", name="Completed jobs", exact=True)).locator("strong")).to_have_text("1")
            expect(page.get_by_text("No jobs yet.", exact=False)).to_have_count(0)
            expect(page.locator(".chart canvas").first).to_be_visible()
            expect(page.get_by_text("Historical backtesting and forward paper trading are not admitted.",
                                    exact=False)).to_be_visible()
            picker = page.get_by_label("Inspect strategy and fold")
            picker.select_option(label="S1 · Fold 1")
            expect(page.get_by_role("heading", name="Win rate", exact=True)).to_be_visible()
            if shot := os.getenv("AQ_M29_SCREENSHOTS"):
                folder = Path(shot)
                folder.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=folder / "research-overview-desktop.png", full_page=True)
                page.get_by_role("heading", name="Simulated trades and equity").locator("..").screenshot(
                    path=folder / "research-equity.png")
            page.reload()
            expect(page.get_by_role("heading", name="Simulated trades and equity")).to_be_visible(timeout=20000)
            jobs = page.request.get(origin + "/api/v1/jobs").json()
            self.assertEqual(len([job for job in jobs if job["spec"]["kind"] == "orchestrator"]), 1)
            page.set_viewport_size({"width": 390, "height": 844})
            self.assertEqual(page.locator("body").evaluate("(body) => body.scrollWidth"), 390)
            if shot:
                page.screenshot(path=folder / "research-overview-mobile.png", full_page=True)
            self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
