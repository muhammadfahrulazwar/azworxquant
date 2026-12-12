"""Browser coverage for the Trading Workstation chart and watchlist (task 9.2).

The chart tests need the verified Lightweight Charts bundle, supplied through the
``AQ_LIGHTWEIGHT_BUNDLE``/``AQ_LIGHTWEIGHT_LICENSE`` environment variables (passed
to the terminal as ``--bundle``/``--license``). The fallback test deliberately
launches the terminal without the bundle so ``window.LightweightCharts`` stays
undefined and the chart degrades to an OHLC table. All tests skip gracefully when
browser dependencies are absent unless ``AQ_REQUIRE_BROWSER=1`` enforces them.
"""

from importlib.util import find_spec
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_v6_mission18 import live, require_terminal

# The code shown in the error state comes from the shared ERROR_MESSAGES table.
CANDLES_UNAVAILABLE = "Candles are unavailable from this source right now."


def _require_browser(test):
    require_terminal()
    if find_spec("playwright") is None:
        if os.environ.get("AQ_REQUIRE_BROWSER") == "1":
            test.fail("mandatory browser dependencies unavailable")
        test.skipTest("browser dependencies unavailable")


def _launch_options():
    channel = os.environ.get("AQ_PLAYWRIGHT_CHANNEL")
    return {"channel": channel} if channel else {}


def _bundle_args():
    bundle = os.environ.get("AQ_LIGHTWEIGHT_BUNDLE")
    license_file = os.environ.get("AQ_LIGHTWEIGHT_LICENSE")
    if bundle and license_file:
        return ("--bundle", bundle, "--license", license_file)
    return None


class TradingChartBrowserTests(unittest.TestCase):
    def test_catalog_selection_clears_stale_price_and_cannot_retarget_runner(self):
        _require_browser(self)
        from playwright.sync_api import expect, sync_playwright

        with TemporaryDirectory() as tmp, sync_playwright() as pw, \
                pw.chromium.launch(**_launch_options()) as browser, live(Path(tmp)) as (origin, token):
            page = browser.new_page()
            entry = {"symbol": "ETH/USDT", "source_kind": "binance", "timeframes": [1, 60],
                     "status": "unavailable", "error": "quote_unavailable"}

            def watchlist(route):
                url = route.request.url
                if "?q=" in url:
                    route.fulfill(json={"matches": [entry], "catalog_available": {"binance": True}})
                elif "?symbols=" in url:
                    route.fulfill(json={"instruments": [entry] if "ETH" in url else []})
                else:
                    route.continue_()

            page.route("**/api/trading/watchlist**", watchlist)
            page.goto(f"{origin}/#{token}")
            page.locator(".ws-watchlist").get_by_text("Find instruments", exact=True).click()
            page.get_by_label("Instrument search").fill("ETH")
            page.get_by_label("Instrument search").press("Enter")
            expect(page.get_by_label("Search results")).to_have_value("ETH/USDT")
            page.get_by_role("button", name="Add to watchlist").click()
            expect(page.get_by_label("Instrument", exact=True)).to_have_value("ETH/USDT")
            expect(page.locator("#aq-ticket-symbol")).to_have_value("ETH/USDT")
            expect(page.locator("#aq-ticket-price")).to_have_value("")
            expect(page.get_by_role("button", name="Deterministic Step")).to_be_disabled()
            expect(page.get_by_label("Timeframe").locator("option")).to_have_count(2)
            expect(page.get_by_role("button", name="ETH/USDT, unavailable")).to_be_visible()
            page.reload()
            expect(page.get_by_role("button", name="ETH/USDT, unavailable")).to_be_visible()

    def test_chart_watchlist_and_fill_markers(self):
        _require_browser(self)
        extra = _bundle_args()
        if extra is None:
            if os.environ.get("AQ_REQUIRE_BROWSER") == "1":
                self.fail("verified chart bundle required for the chart test")
            self.skipTest("verified chart bundle unavailable")
        from playwright.sync_api import expect, sync_playwright

        with TemporaryDirectory() as tmp, sync_playwright() as pw, \
                pw.chromium.launch(**_launch_options()) as browser:
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            root = Path(tmp)
            with live(root, extra) as (origin, token):
                page.goto(f"{origin}/#{token}")
                page.get_by_role("link", name="Trading", exact=True).click()

                chart = page.locator(".ws-chart")
                # Default XAU/USD synthetic candlestick renders with the verified bundle.
                expect(chart.locator("canvas").first).to_be_visible()
                expect(chart.locator('.panel-header [data-provenance="SYNTHETIC"]')).to_be_visible()

                # Switching timeframe reloads; the accessible name reflects the new timeframe.
                chart.get_by_label("Timeframe", exact=True).select_option("5")
                expect(chart.locator('[aria-label*="5m candlestick chart"]')).to_be_visible()
                expect(chart.locator("canvas").first).to_be_visible()

                # Switching instrument shows READ-ONLY MARKET. ccxt is absent from the
                # test venv, so the public path returns 503 and the chart shows an error
                # state with Retry (a canvas appears instead only if a market library is
                # installed). Either way the view must not crash.
                chart.get_by_label("Instrument", exact=True).select_option("BTC/USDT")
                expect(chart.locator('.panel-header [data-provenance="READ-ONLY MARKET"]')).to_be_visible()
                retry = chart.get_by_role("button", name="Retry")
                canvas = chart.locator("canvas")
                expect(retry.or_(canvas).first).to_be_visible()
                if retry.is_visible():
                    expect(chart.get_by_text(CANDLES_UNAVAILABLE)).to_be_visible()

                # Watchlist: XAU/USD synthetic and BTC/USDT public read-only.
                watch = page.locator(".ws-watchlist")
                expect(watch.locator('.watch-row [data-provenance="SYNTHETIC"]')).to_be_visible()
                expect(watch.locator(".watch-row", has_text="BTC/USDT")).to_be_visible()

                # Selecting a row prefills the Order_Ticket symbol through the setTicket bridge.
                watch.locator(".watch-row", has_text="BTC/USDT").click()
                expect(page.locator("#aq-ticket-symbol")).to_have_value("BTC/USDT")
                watch.locator(".watch-row", has_text="XAU/USD").click()
                expect(page.locator("#aq-ticket-symbol")).to_have_value("XAU/USD")
                expect(chart.locator("canvas").first).to_be_visible()

                # Pause refresh toggles its label.
                page.get_by_role("button", name="Pause refresh").click()
                expect(page.get_by_role("button", name="Resume refresh")).to_be_visible()

                # A FILLED BUY for the charted symbol records a fill marker on the chart.
                # Operating_Mode is a segmented radiogroup (task 9.3); pick Semi-auto by role.
                page.get_by_role("radio", name="Semi-auto", exact=True).click()
                expect(page.get_by_role("radio", name="Semi-auto", exact=True)).to_have_attribute("aria-checked", "true")
                page.get_by_role("button", name="BUY", exact=True).click()
                page.get_by_role("button", name="Orders", exact=True).click()
                page.get_by_role("button", name="Approve", exact=True).click()
                frame = chart.locator(".chart-frame")
                expect(frame).to_have_attribute("data-fill-markers", "0")
                chart.get_by_label("Series", exact=True).select_option("paper")
                expect(chart.locator('.panel-header [data-provenance="PAPER"]')).to_be_visible()
                expect(chart.locator("canvas").first).to_be_visible()
                expect(frame).to_have_attribute("data-fill-markers", "1")
                expect(chart.locator(".chart-summary")).to_contain_text("latest fill price")
                chart.get_by_label("Instrument", exact=True).select_option("BTC/USDT")
                expect(frame).to_have_attribute("data-fill-markers", "0")

                # 390px width: no horizontal document scroll (Req 18.1).
                page.set_viewport_size({"width": 390, "height": 844})
                no_horizontal_scroll = page.evaluate(
                    "() => document.documentElement.scrollWidth <= document.documentElement.clientWidth")
                self.assertTrue(no_horizontal_scroll)
                self.assertEqual(errors, [])

    def test_chart_table_fallback_without_bundle(self):
        _require_browser(self)
        from playwright.sync_api import expect, sync_playwright

        with TemporaryDirectory() as tmp, sync_playwright() as pw, \
                pw.chromium.launch(**_launch_options()) as browser:
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            root = Path(tmp)
            # No --bundle/--license: the verified chart bundle is not served, so
            # window.LightweightCharts stays undefined and the chart falls back to an
            # OHLC table (Req 6.7). The synthetic candle endpoint still returns bars.
            with live(root) as (origin, token):
                page.goto(f"{origin}/#{token}")
                page.get_by_role("link", name="Trading", exact=True).click()
                chart = page.locator(".ws-chart")
                expect(chart.get_by_text("Interactive charts are unavailable.")).to_be_visible()
                expect(chart.get_by_role("columnheader", name="Open")).to_be_visible()
                expect(chart.locator("canvas")).to_have_count(0)
                self.assertIsNone(page.evaluate("() => window.LightweightCharts ?? null"))
                self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
