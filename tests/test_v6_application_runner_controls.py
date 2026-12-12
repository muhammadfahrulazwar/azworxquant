"""Browser coverage for the Trading Workstation Autonomous_Runner controls (task 9.5).

Covers the runner status line (Req 9.1), the Start/Pause/Resume/Deterministic
Step/Stop controls (Req 9.2) enabled only in valid states (Req 9.3), the
decision source selector and its AI-unavailable reason (Req 9.4), the decision
history columns (Req 9.5), status polling no faster than every 2 seconds while
running (Req 9.6) and the SYNTHETIC feed label (Req 9.7). Skips when browser
dependencies are absent unless ``AQ_REQUIRE_BROWSER=1`` enforces them.
"""

from importlib.util import find_spec
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
import unittest

from test_v6_mission18 import live, poll, require_terminal

HISTORY_COLUMNS = ["Time", "Symbol", "Price", "Source", "Decision", "Reason", "Decision source", "Execution status"]
CONTROLS = ["Start Runner", "Deterministic Step", "Pause", "Resume", "Stop Runner"]


class RunnerControlsBrowserTests(unittest.TestCase):
    def test_runner_controls_history_and_polling(self):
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
            status_requests = []
            page.on("request", lambda req: status_requests.append(monotonic())
                    if req.url.endswith("/api/trading/autonomous/status") else None)
            with live(Path(tmp)) as (origin, token):
                runner_status = lambda: page.request.get(origin + "/api/trading/autonomous/status").json()  # noqa: E731
                page.goto(f"{origin}/#{token}")
                page.get_by_role("link", name="Trading", exact=True).click()
                panel = page.get_by_role("region", name="Bot controls", exact=True)
                panel.locator("summary", has_text="Bot settings and history").click()
                buttons = {name: panel.get_by_role("button", name=name, exact=True) for name in CONTROLS}

                def expect_enabled(*enabled):
                    for name, control in buttons.items():
                        (expect(control).to_be_enabled if name in enabled else expect(control).to_be_disabled)()

                # SYNTHETIC feed label and forward-paper statement (Req 9.7).
                expect(panel.locator(".panel-header").get_by_text("SYNTHETIC", exact=True)).to_be_visible()
                expect(panel.get_by_text("SYNTHETIC feed only. Forward paper trading on external feeds is not admitted.",
                                         exact=True)).to_be_visible()

                # Status line and stopped-state controls (Req 9.1, 9.3).
                expect(panel.get_by_text("Stopped", exact=True)).to_be_visible()
                expect(panel.get_by_text("Interval 2", exact=False)).to_be_visible()
                expect_enabled("Start Runner", "Deterministic Step")
                expect(panel.get_by_text("No runner decisions yet.", exact=True)).to_be_visible()

                # Decision source selector mirrors ai-status (Req 9.4).
                decision = panel.get_by_label("Decision source", exact=True)
                options_text = decision.locator("option").all_inner_texts()
                self.assertEqual(options_text, ["Deterministic S2", "AI proposal (one attempt)"])
                ai = page.request.get(origin + "/api/trading/ai-status").json()
                ai_option = decision.locator('option[value="ai"]')
                if ai["attempt_available"]:
                    expect(ai_option).to_be_enabled()
                else:
                    expect(ai_option).to_be_disabled()
                    expect(panel.get_by_text("AI proposal unavailable:", exact=False)).to_be_visible()

                # Deterministic Step adds one history row with every column (Req 9.2, 9.5).
                buttons["Deterministic Step"].click()
                history = panel.get_by_role("region", name="Runner decision history", exact=True)
                for name in HISTORY_COLUMNS:
                    expect(history.get_by_role("columnheader", name=name, exact=True)).to_be_visible()
                expect(history.locator("tbody tr")).to_have_count(1)
                expect(history.locator("tbody tr").first.get_by_text("deterministic", exact=True)).to_be_visible()
                expect(panel.get_by_text("Ticks: 1", exact=False)).to_be_visible()
                self.assertEqual(runner_status()["ticks_processed"], 1)

                # Running: only Pause and Stop are valid (Req 9.3).
                decision.select_option("deterministic")
                buttons["Start Runner"].click()
                poll(runner_status, lambda s: s["state"] == "running")
                expect(panel.get_by_text("Running", exact=True)).to_be_visible()
                expect_enabled("Pause", "Stop Runner")

                # Polling refreshes history without interaction, never faster than 2 s (Req 9.6).
                # wait_for_timeout (not time.sleep) keeps the sync API dispatching
                # request events as they happen, so the timestamps are real.
                page.wait_for_timeout(100)
                window_start = monotonic()
                page.wait_for_timeout(6500)
                window = [t for t in status_requests if t >= window_start]
                self.assertGreaterEqual(len(window), 2)
                gaps = [b - a for a, b in zip(window, window[1:])]
                self.assertTrue(all(gap >= 1.9 for gap in gaps), gaps)
                expect(history.locator("tbody tr")).not_to_have_count(1)
                self.assertGreater(len(history.locator("tbody tr").all()), 2)

                # Paused: only Resume and Stop are valid; resume returns to running.
                buttons["Pause"].click()
                poll(runner_status, lambda s: s["state"] == "paused")
                expect_enabled("Resume", "Stop Runner")
                buttons["Resume"].click()
                poll(runner_status, lambda s: s["state"] == "running")
                expect_enabled("Pause", "Stop Runner")

                buttons["Stop Runner"].click()
                poll(runner_status, lambda s: s["state"] == "stopped")
                expect(panel.get_by_text("Stopped", exact=True)).to_be_visible()
                expect_enabled("Start Runner", "Deterministic Step")
            self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
