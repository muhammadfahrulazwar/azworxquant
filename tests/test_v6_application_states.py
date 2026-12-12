"""Provenance labels and asynchronous panel states on the research pages.

Covers task 16 of the application-completion spec (Requirements 3.1, 3.3, 3.7,
4.3, 4.4, 4.8): a failed research read shows a role="alert" message with the
raw code as secondary text and a Retry that re-sends only the failed read; the
AI gateway's connected: false is shown as a disconnected state linking to
Connections; research panels carry a Provenance_Label derived from backend
fields. Reuses the live terminal + Playwright harness from test_v6_mission18 and
skips when a browser is unavailable unless AQ_REQUIRE_BROWSER=1. Set
AQ_PLAYWRIGHT_CHANNEL=msedge to run in Edge.
"""

from importlib.util import find_spec
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import urlparse

from test_v6_mission18 import open_context, live, require_terminal


class ResearchStateTests(unittest.TestCase):
    def test_retry_resends_only_failed_read_and_labels_are_derived(self):
        require_terminal()
        if find_spec("playwright") is None:
            if os.getenv("AQ_REQUIRE_BROWSER") == "1":
                self.fail("Playwright required")
            self.skipTest("Playwright required")
        from playwright.sync_api import expect, sync_playwright

        launch = {"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.getenv("AQ_PLAYWRIGHT_CHANNEL") else {}
        with TemporaryDirectory() as temp, live(Path(temp)) as (origin, token), \
                sync_playwright() as p, p.chromium.launch(**launch) as browser:
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin + "/#" + token)
            open_context(page, "Intelligence", "Research Overview")
            expect(page.get_by_role("button", name="Run complete research preview")).to_be_visible()

            # Req 4.4: ai-status reports connected: false -> disconnected state with the
            # reported reason and a link to Connections.
            activity = page.locator(".panel").filter(
                has=page.get_by_role("heading", name="Activity and status", exact=True))
            note = activity.locator(".state-disconnected")
            expect(note).to_contain_text("AI gateway not connected. External AI calls are not authorized")
            expect(note.get_by_role("link", name="Open Connections", exact=True)).to_have_attribute(
                "href", "#connections")

            # Req 3.1/3.2: no archive captured -> the observed-market panel says UNAVAILABLE.
            observed = page.locator("section.panel").filter(
                has=page.get_by_role("heading", name="Observed market data", exact=True))
            expect(observed.locator(".panel-provenance")).to_have_text("UNAVAILABLE")

            reasons = page.evaluate("""() => [
                AQ.gatewayReason({connected: true}), AQ.gatewayReason({}),
                AQ.gatewayReason({external_authorized: true}),
                AQ.gatewayReason({external_authorized: true, has_gateway_secret: true, connected: false})]""")
            self.assertIsNone(reasons[0])
            self.assertEqual(reasons[1:], [
                "External AI calls are not authorized for this terminal session.",
                "No gateway API key is held in session memory.",
                "No usable gateway route is configured."])

            # Req 4.3/4.8: fail the experiments read once; /jobs succeeds.
            counts = {"/api/v1/jobs": 0, "/api/v1/evidence/experiments": 0}
            failed = {"done": False}

            def count(request):
                path = urlparse(request.url).path
                if path in counts:
                    counts[path] += 1

            def fail_once(route):
                if failed["done"]:
                    route.continue_()
                    return
                failed["done"] = True
                route.fulfill(status=409, content_type="application/json",
                              body=json.dumps({"error": "artifact_integrity_failed"}))

            page.on("request", count)
            page.route("**/api/v1/evidence/experiments*", fail_once)
            open_context(page, "Intelligence", "Experiment History")
            alert = page.locator("#content [role=alert]").filter(has_text="artifact_integrity_failed")
            expect(alert).to_be_visible()
            expect(alert.get_by_text("Blocked · The selected artifact failed verification.", exact=True)) \
                .to_be_visible()
            expect(alert.locator(".error-code")).to_have_text("Code: artifact_integrity_failed")
            self.assertEqual(counts, {"/api/v1/jobs": 1, "/api/v1/evidence/experiments": 1})

            alert.get_by_role("button", name="Retry", exact=True).click()
            expect(page.get_by_text("No verified experiment records yet.", exact=True)).to_be_visible()
            expect(page.locator("#content [role=alert]")).to_have_count(0)
            # Only the failed read was sent again; the successful /jobs read was replayed.
            self.assertEqual(counts, {"/api/v1/jobs": 1, "/api/v1/evidence/experiments": 2})
            page.unroute("**/api/v1/evidence/experiments*", fail_once)
            page.remove_listener("request", count)

            # Req 3.1/3.2: the Market Data candle panel label follows the capture snapshot.
            open_context(page, "Trading", "Market Data")
            candles = page.locator("section.panel").filter(
                has=page.get_by_role("heading", name="BTC/USDT hourly candles", exact=True))
            expect(candles.locator(".panel-provenance")).to_have_text("UNAVAILABLE")
            capture = page.get_by_role("button", name="Capture synthetic month", exact=True)
            capture.click()
            expect(candles.locator(".panel-provenance")).to_have_text("SYNTHETIC", timeout=20000)
            expect(capture).to_be_enabled()

            self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
