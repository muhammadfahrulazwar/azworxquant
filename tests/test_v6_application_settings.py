"""Settings page (task 14 of the application-completion spec; Requirements 11.6,
11.7, 17.1-17.6).

Browser test on the live loopback terminal (harness from test_v6_mission18):
preferences apply without a reload and persist in the Preference_Store, the
ceiling-bounded Risk_Limits editor accepts a tighter value and rejects an
above-ceiling value inline with every limit unchanged, short selling is shown
as disabled with no control, and diagnostics come from GET /api/v1/health with
a link to Security & Admission. Skips when Playwright is unavailable unless
AQ_REQUIRE_BROWSER=1. Set AQ_PLAYWRIGHT_CHANNEL=msedge to run in Edge.
"""

from importlib.util import find_spec
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_v6_mission18 import live, require_terminal


CEILINGS = {"max_drawdown_pct": "15.0", "max_position_pct": "25.0", "max_aggregate_exposure_pct": "100.0",
            "stop_loss_pct": "0.015", "take_profit_pct": "0.03"}
READ_RISK = "() => fetch('/api/trading/risk', {credentials: 'same-origin'}).then(r => r.json())"


class SettingsBrowserTests(unittest.TestCase):
    def _browser_available(self):
        if find_spec("playwright") is None:
            if os.getenv("AQ_REQUIRE_BROWSER") == "1":
                self.fail("Playwright is required")
            self.skipTest("Playwright is required")

    def test_preferences_apply_without_reload_and_risk_editor_respects_shipped_ceilings(self):
        require_terminal()
        self._browser_available()
        from playwright.sync_api import expect, sync_playwright

        launch = {"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.getenv("AQ_PLAYWRIGHT_CHANNEL") else {}
        if os.getenv("AQ_OVERVIEW_BROWSER_EXECUTABLE"):
            launch = {"executable_path": os.environ["AQ_OVERVIEW_BROWSER_EXECUTABLE"]}

        with TemporaryDirectory() as temp, live(Path(temp)) as (origin, token), \
                sync_playwright() as p, p.chromium.launch(**launch) as browser:
            page = browser.new_page(viewport={"width": 1280, "height": 1000})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            risk_posts = []
            page.on("request", lambda r: risk_posts.append(r.url)
                    if r.method == "POST" and r.url.endswith("/api/trading/risk") else None)
            page.goto(origin + "/#" + token)
            page.get_by_role("link", name="Settings", exact=True).click()
            expect(page.get_by_role("heading", level=1, name="Settings", exact=True)).to_be_visible()

            # Req 17.1/17.3: defaults UTC, comfortable, auto-refresh on.
            prefs = page.locator("#settings-preferences")
            timezone = page.get_by_label("Display time zone")
            density = prefs.get_by_role("radiogroup", name="Table density")
            refresh = prefs.get_by_role("radiogroup", name="Automatic market refresh")
            expect(timezone).to_have_value("UTC")
            expect(density.get_by_role("radio", name="Comfortable")).to_have_attribute("aria-checked", "true")
            expect(refresh.get_by_role("radio", name="On")).to_have_attribute("aria-checked", "true")
            self.assertEqual(page.evaluate("document.documentElement.dataset.density"), "comfortable")
            preview = page.locator("#settings-time-preview")
            expect(preview).to_contain_text("UTC")

            # Req 17.2: changes are stored and applied without a page reload.
            page.evaluate("window.__aqNoReload = true")
            timezone.select_option("Asia/Jakarta")
            expect(preview).to_contain_text("GMT+7")
            density.get_by_role("radio", name="Compact").click()
            page.wait_for_function("document.documentElement.dataset.density === 'compact'")
            refresh.get_by_role("radio", name="Off").click()
            expect(refresh.get_by_role("radio", name="Off")).to_have_attribute("aria-checked", "true")
            stored = json.loads(page.evaluate("localStorage.getItem('aq.prefs')"))
            # Req 17.6: exactly the three non-sensitive keys.
            self.assertEqual(stored, {"timezone": "Asia/Jakarta", "density": "compact", "autoRefresh": False})
            self.assertEqual(page.evaluate("Object.keys(localStorage)"), ["aq.prefs"])

            # The Trading Workstation picks up auto-refresh off and the Jakarta zone, still without reload.
            page.get_by_role("link", name="Trading", exact=True).click()
            watch_status = page.get_by_role("status").filter(has_text="auto-refresh")
            expect(watch_status).to_contain_text("auto-refresh paused")
            expect(watch_status).to_contain_text("GMT+7")
            self.assertTrue(page.evaluate("window.__aqNoReload === true"))

            # Req 17.3: a reload applies the stored preferences.
            page.reload()
            page.get_by_role("link", name="Settings", exact=True).click()
            expect(page.get_by_role("heading", level=1, name="Settings", exact=True)).to_be_visible()
            expect(page.get_by_label("Display time zone")).to_have_value("Asia/Jakarta")
            expect(page.locator("#settings-preferences").get_by_role("radiogroup", name="Table density")
                   .get_by_role("radio", name="Compact")).to_have_attribute("aria-checked", "true")
            self.assertEqual(page.evaluate("document.documentElement.dataset.density"), "compact")

            # Req 11.6: each limit with its ceiling and the fixed-ceiling statement.
            page.get_by_role("link", name="Risk management", exact=True).click()
            risk = page.locator("#settings-risk")
            expect(risk).to_contain_text("Shipped ceilings are fixed. Active limits may be adjusted within those ceilings.")
            drawdown = page.get_by_label("Maximum drawdown (%)")
            position = page.get_by_label("Maximum position size (% of cash)")
            expect(drawdown).to_have_value("15.0")
            expect(page.locator("#risk-max_drawdown_pct-limits")).to_have_text("Applied 15.0 · Ceiling 15.0")
            expect(page.locator("#risk-stop_loss_pct-limits")).to_have_text("Applied 0.015 · Ceiling 0.015")

            # Req 11.7: short selling disabled with no control to enable it.
            expect(risk).to_contain_text("Short selling")
            expect(risk).to_contain_text("Disabled.")
            self.assertEqual(risk.get_by_role("checkbox").count(), 0)
            self.assertEqual(risk.get_by_role("switch").count(), 0)
            self.assertEqual(risk.get_by_role("button", name="short", exact=False).count(), 0)

            save = risk.get_by_role("button", name="Save risk limits")
            # Malformed input is blocked inline and never reaches the network.
            position.fill("abc")
            save.click()
            expect(position).to_have_attribute("aria-invalid", "true")
            expect(risk.get_by_role("alert")).to_contain_text("Enter a positive decimal number")
            self.assertEqual(risk_posts, [])

            # Tightening is accepted, applied and persisted.
            position.fill("20")
            save.click()
            expect(page.locator("#risk-max_position_pct-limits")).to_have_text("Applied 20 · Ceiling 25.0")
            expect(page.get_by_text("Risk limits saved.", exact=True)).to_be_visible()
            self.assertEqual(page.evaluate(READ_RISK)["limits"], {**CEILINGS, "max_position_pct": "20"})
            saved = json.loads((Path(temp) / "jobs" / "trading_settings.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["risk"]["max_position_pct"], "20")

            # Above the ceiling: inline risk_limit_out_of_bounds, every limit unchanged.
            drawdown.fill("15.01")
            position.fill("10")
            save.click()
            alert = risk.get_by_role("alert").filter(has_text="risk_limit_out_of_bounds")
            expect(alert).to_contain_text("no higher than its shipped ceiling")
            expect(page.locator("#risk-max_drawdown_pct-limits")).to_have_text("Applied 15.0 · Ceiling 15.0")
            expect(page.locator("#risk-max_position_pct-limits")).to_have_text("Applied 20 · Ceiling 25.0")
            expect(drawdown).to_have_value("15.01")  # kept for correction
            self.assertEqual(page.evaluate(READ_RISK)["limits"], {**CEILINGS, "max_position_pct": "20"})
            self.assertEqual(len(risk_posts), 2)

            # EV-02: a valid value above the active limit can still be saved.
            drawdown.fill("15.0")
            position.fill("22")
            save.click()
            expect(page.locator("#risk-max_position_pct-limits")).to_have_text("Applied 22 · Ceiling 25.0")
            self.assertEqual(page.evaluate(READ_RISK)["limits"], {**CEILINGS, "max_position_pct": "22"})
            saved = json.loads((Path(temp) / "jobs" / "trading_settings.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["risk"]["max_position_pct"], "22")

            # Req 17.5: diagnostics from /api/v1/health and a link to Security & Admission.
            page.get_by_role("link", name="Diagnostics", exact=True).click()
            diag = page.locator("#settings-diagnostics")
            expect(diag).to_contain_text("ready")
            expect(diag.get_by_role("region", name="Engine availability")).to_contain_text("stdlib-reference")
            link = diag.get_by_role("link", name="Open Security & Admission")
            expect(link).to_have_attribute("href", "#security")
            link.click()
            expect(page.get_by_role("heading", level=1, name="Security & Admission", exact=True)).to_be_visible()
            self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
