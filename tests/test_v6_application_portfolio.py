"""Portfolio & History page (tasks 12.1-12.2, Requirements 13.1-13.8).

Runs the live loopback terminal with the verified Lightweight Charts bundle
(``AQ_LIGHTWEIGHT_BUNDLE``/``AQ_LIGHTWEIGHT_LICENSE``) and a Playwright browser
(``AQ_PLAYWRIGHT_CHANNEL`` selects e.g. ``msedge``). Paper fills are created through
the authenticated browser context against the real Paper_Engine; every expected
value is derived from the backend's own ``/api/trading/*`` responses. Skips unless
``AQ_REQUIRE_BROWSER=1`` forces a hard failure.
"""

from __future__ import annotations

import csv
from decimal import Decimal
from importlib.util import find_spec
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_v6_mission18 import live, require_terminal

BALANCE_TILES = ["Starting balance", "Cash balance", "Equity", "Realized PnL", "Unrealized PnL", "Drawdown"]
METRIC_TILES = ["Closed trades", "Wins", "Losses", "Win rate", "Gross profit", "Gross loss", "Profit factor",
                "Average realized PnL per trade"]


def money(value: str) -> str:
    """Python mirror of AQ.money for plain decimal strings (USD)."""
    text = str(value)
    sign = "-" if text.startswith("-") else ""
    whole, _, fraction = text.lstrip("+-").partition(".")
    return f"{sign}${int(whole):,}.{fraction.ljust(2, '0')}"


class PortfolioBrowserTests(unittest.TestCase):
    def test_portfolio_panels_metrics_journal_filters_and_connectors(self) -> None:
        require_terminal()
        bundle, license_file = (os.getenv(key) for key in ("AQ_LIGHTWEIGHT_BUNDLE", "AQ_LIGHTWEIGHT_LICENSE"))
        if not bundle or not license_file or find_spec("playwright") is None:
            if os.getenv("AQ_REQUIRE_BROWSER") == "1":
                self.fail("Playwright and verified chart assets required")
            self.skipTest("Playwright and verified chart assets required")
        from playwright.sync_api import expect, sync_playwright

        launch = {"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.getenv("AQ_PLAYWRIGHT_CHANNEL") else {}
        with TemporaryDirectory() as temp, live(Path(temp), ("--bundle", bundle, "--license", license_file)) as (
            origin, token
        ), sync_playwright() as p, p.chromium.launch(**launch) as browser:
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            errors: list[str] = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin + "/#" + token)
            expect(page.get_by_role("heading", level=1, name="Trading", exact=True)).to_be_visible()
            headers = {"Origin": origin, "X-AQ-Local": "1", "Content-Type": "application/json"}

            def post(path: str, body: dict) -> dict:
                response = page.request.post(origin + path, headers=headers, data=json.dumps(body))
                self.assertTrue(response.ok, response.text())
                return response.json()

            def get(path: str) -> dict:
                response = page.request.get(origin + path)
                self.assertTrue(response.ok, response.text())
                return response.json()

            def panel(title: str):
                return page.locator("section.panel").filter(
                    has=page.get_by_role("heading", level=2, name=title, exact=True))

            def tile(section, label: str):
                return section.locator(".stat-tile").filter(
                    has=page.get_by_role("heading", name=label, exact=True))

            def open_portfolio() -> None:
                page.get_by_role("link", name="Portfolio", exact=True).click()
                expect(page.get_by_role("heading", level=1, name="Portfolio", exact=True)).to_be_visible()
                expect(page.locator("#content")).to_have_attribute("aria-busy", "false", timeout=15000)

            # --- Fresh workspace: honest empty states and labels (Req 3.6, 13.3).
            open_portfolio()
            self.assertEqual(page.get_by_text("is being assembled", exact=False).count(), 0)
            balances = panel("Paper balances")
            for label in BALANCE_TILES:
                expect(tile(balances, label)).to_be_visible()
                expect(tile(balances, label).locator(".prov-paper")).to_have_text("PAPER")
            expect(balances.locator(".panel-header .prov-paper")).to_have_text("PAPER")
            fresh = get("/api/trading/summary")
            expect(tile(balances, "Starting balance").locator(".stat-value")).to_have_text(
                money(fresh["starting_balance"]))
            metrics = panel("Performance metrics")
            for label in METRIC_TILES:
                expect(tile(metrics, label)).to_be_visible()
            expect(tile(metrics, "Win rate").locator(".stat-value")).to_have_text("No closed trades")
            expect(tile(metrics, "Closed trades").locator(".stat-value")).to_have_text("0")
            expect(panel("Trading journal").get_by_text("No paper orders or runner decisions yet.")).to_be_visible()
            expect(panel("Execution history").get_by_text("No filled paper orders yet.")).to_be_visible()
            expect(panel("Closed positions").get_by_text("No closed paper positions yet.")).to_be_visible()

            # --- One winning round trip: "No losing trades" (Req 3.5).
            post("/api/trading/mode", {"mode": "autonomous"})
            buy = post("/api/trading/signal", {"symbol": "XAU/USD", "decision": "BUY", "price": "2650.00",
                                               "qty": "0.5", "strategy": "S2", "reason": "portfolio buy"})
            self.assertEqual(buy["result"]["status"], "filled", buy)
            sell = post("/api/trading/signal", {"symbol": "XAU/USD", "decision": "SELL", "price": "2700.00",
                                                "qty": "0.5", "strategy": "S2", "reason": "portfolio sell"})
            self.assertEqual(sell["result"]["status"], "filled", sell)
            page.reload()
            expect(page.get_by_role("heading", level=1, name="Portfolio", exact=True)).to_be_visible()
            metrics = panel("Performance metrics")
            expect(tile(metrics, "Profit factor").locator(".stat-value")).to_have_text("No losing trades",
                                                                                   timeout=15000)
            expect(tile(metrics, "Win rate").locator(".stat-value")).to_have_text("100.00%")

            # --- A losing round trip, a pending intent and a runner decision.
            post("/api/trading/signal", {"symbol": "BTC/USDT", "decision": "BUY", "price": "60000.00",
                                         "qty": "0.01", "strategy": "S1", "reason": "portfolio btc buy"})
            post("/api/trading/signal", {"symbol": "BTC/USDT", "decision": "SELL", "price": "59000.00",
                                         "qty": "0.01", "strategy": "S1", "reason": "portfolio btc sell"})
            post("/api/trading/mode", {"mode": "semi-auto"})
            pending = post("/api/trading/signal", {"symbol": "XAU/USD", "decision": "BUY", "price": "2655.00",
                                                   "qty": "0.1", "strategy": "S2", "reason": "portfolio intent"})
            self.assertEqual(pending["result"]["status"], "pending_approval", pending)
            post("/api/trading/autonomous/step", {})

            summary = get("/api/trading/summary")
            runner = get("/api/trading/autonomous/status")
            connectors = get("/api/trading/connectors")["connectors"]
            closed = summary["closed_positions"]
            pnls = [Decimal(p["realized_pnl"]) for p in closed]
            wins = [v for v in pnls if v > 0]
            losses = [-v for v in pnls if v < 0]
            self.assertEqual((len(closed), len(wins), len(losses)), (2, 1, 1), closed)
            factor = (sum(wins) / sum(losses)).quantize(Decimal("0.01"), rounding="ROUND_HALF_UP")
            average = (sum(pnls) / len(pnls)).quantize(Decimal("0.01"), rounding="ROUND_HALF_UP")

            page.reload()
            expect(page.get_by_role("heading", level=1, name="Portfolio", exact=True)).to_be_visible()
            expect(page.locator("#content")).to_have_attribute("aria-busy", "false", timeout=15000)

            # Balances from the summary (Req 13.1).
            balances = panel("Paper balances")
            for label, key in [("Cash balance", "cash_balance"), ("Equity", "equity"),
                               ("Realized PnL", "realized_pnl")]:
                expect(tile(balances, label).locator(".stat-value")).to_contain_text(money(summary[key]).lstrip("-"))
            expect(tile(balances, "Drawdown").locator(".stat-value")).to_have_text(summary["drawdown_pct"] + "%")

            # Equity and drawdown charts render from equity_curve with the bundle (Req 13.2).
            for title in ("Equity curve (USD)", "Drawdown (%)"):
                section = panel(title)
                expect(section.locator(".chart canvas").first).to_be_visible()
                expect(section.locator(".chart-summary")).to_contain_text(f"{len(summary['equity_curve'])} points")

            # Performance metrics from closed positions (Req 13.3).
            metrics = panel("Performance metrics")
            expect(tile(metrics, "Closed trades").locator(".stat-value")).to_have_text("2")
            expect(tile(metrics, "Wins").locator(".stat-value")).to_have_text("1")
            expect(tile(metrics, "Losses").locator(".stat-value")).to_have_text("1")
            expect(tile(metrics, "Win rate").locator(".stat-value")).to_have_text("50.00%")
            expect(tile(metrics, "Gross profit").locator(".stat-value")).to_have_text(money(str(sum(wins))))
            expect(tile(metrics, "Gross loss").locator(".stat-value")).to_have_text(money(str(sum(losses))))
            expect(tile(metrics, "Profit factor").locator(".stat-value")).to_have_text(str(factor))
            expect(tile(metrics, "Average realized PnL per trade").locator(".stat-value")).to_contain_text(
                money(str(average)).lstrip("-"))

            # Execution history: FILLED orders with fill price, fee and notional (Req 13.5).
            fills = [o for o in summary["orders"] if o["status"] == "FILLED"]
            self.assertEqual(len(fills), 4)
            executions = panel("Execution history")
            for header in ("Fill price", "Fee", "Notional"):
                expect(executions.get_by_role("columnheader", name=header, exact=True)).to_be_visible()
            expect(executions.locator("tbody tr")).to_have_count(len(fills))
            first = fills[0]
            row = executions.locator("tbody tr").first
            expect(row.locator("td").nth(4)).to_have_text(money(first["price"]))
            expect(row.locator("td").nth(5)).to_have_text(money(first["fee"]))
            expect(row.locator("td").nth(6)).to_have_text(money(str(Decimal(first["qty"]) * Decimal(first["price"]))))

            # Closed positions with entry, exit, quantity, PnL and times (Req 13.6).
            closed_panel = panel("Closed positions")
            for header in ("Entry price", "Exit price", "Quantity", "Realized PnL", "Open time", "Close time"):
                expect(closed_panel.get_by_role("columnheader", name=header, exact=True)).to_be_visible()
            expect(closed_panel.locator("tbody tr")).to_have_count(2)
            expect(closed_panel.locator("tbody tr").first.locator("td").nth(4)).to_have_text(
                money(closed[0]["current_price"]))

            # Trading journal: orders + runner decisions, newest first, filters (Req 13.4).
            journal = panel("Trading journal")
            total = len(summary["orders"]) + len(runner["history"])
            self.assertGreaterEqual(len(runner["history"]), 1)
            body_rows = journal.locator("tbody tr")
            expect(body_rows).to_have_count(total)
            expect(journal.get_by_role("status")).to_have_text(f"Showing {total} of {total} journal entries.")
            times = journal.locator("tbody tr td:first-child").all_text_contents()
            self.assertEqual(times, sorted(times, reverse=True))
            displayed = page.evaluate("() => AQ.portfolio.displayedJournal()")
            cells = journal.locator("tbody tr").evaluate_all(
                "rows => rows.map(r => [...r.cells].map(c => c.textContent))")
            self.assertEqual(displayed["rows"], cells)
            self.assertEqual(displayed["columns"], journal.locator("thead th").all_text_contents())

            source = page.locator("#portfolio-journal-source")
            source.select_option("Runner decision")
            expect(body_rows).to_have_count(len(runner["history"]))
            self.assertEqual(set(journal.locator("tbody tr td:nth-child(2)").all_text_contents()),
                             {"Runner decision"})
            source.select_option("Paper order")
            page.locator("#portfolio-journal-symbol").select_option("BTC/USDT")
            btc = [o for o in summary["orders"] if o["symbol"] == "BTC/USDT"]
            expect(body_rows).to_have_count(len(btc))
            self.assertEqual(set(journal.locator("tbody tr td:nth-child(3)").all_text_contents()), {"BTC/USDT"})
            page.locator("#portfolio-journal-side").select_option("SELL")
            expect(body_rows).to_have_count(len([o for o in btc if o["side"] == "SELL"]))
            page.locator("#portfolio-journal-symbol").select_option("")
            page.locator("#portfolio-journal-side").select_option("")
            page.locator("#portfolio-journal-status").select_option("PENDING_APPROVAL")
            expect(body_rows).to_have_count(len([o for o in summary["orders"] if o["status"] == "PENDING_APPROVAL"]))
            self.assertEqual(len(page.evaluate("() => AQ.portfolio.displayedJournal().rows")), body_rows.count())

            # External connectors: only connected:true summaries, labeled by mode (Req 13.8).
            page.locator("summary", has_text="External accounts").click()
            accounts = panel("External connector accounts")
            external = [c for c in connectors if c["kind"] != "paper"]
            for connector in external:
                expect(accounts.locator(f'[data-connector="{connector["connector_id"]}"]')).to_have_count(
                    1 if connector["connected"] is True else 0)
            if not any(c["connected"] is True for c in external):
                expect(accounts.get_by_text("No external connector is connected.", exact=False)).to_be_visible()
            for connector in [c for c in external if c["connected"] is not True]:
                expect(accounts.get_by_text(connector["name"], exact=True)).to_have_count(0)

            # Render branch for a connected connector, using a stubbed connector list (UI only;
            # no backend state changes): the connected demo summary appears with its DEMO
            # label and mode, and the disconnected connector's summary stays hidden.
            stub = {"connectors": [
                {"connector_id": "paper", "name": "Built-in Paper Account", "kind": "paper", "connected": True,
                 "mode": "paper", "status_text": "Ready", "account_summary": {"starting_balance": "10000.00"}},
                {"connector_id": "mt5", "name": "MetaTrader 5 (Forex & XAU/USD)", "kind": "mt5", "connected": True,
                 "mode": "demo", "status_text": "Connected to MT5 Demo (Demo-Server)",
                 "account_summary": {"login": "12345", "balance": "5000.00", "trade_mode": "DEMO"}},
                {"connector_id": "solana", "name": "Solana RPC (Public Wallet Monitor)", "kind": "solana",
                 "connected": False, "mode": "unavailable", "status_text": "No public wallet address configured",
                 "account_summary": {"wallet": "hidden-wallet"}},
            ]}
            page.route("**/api/trading/connectors", lambda route: route.fulfill(
                status=200, content_type="application/json", body=json.dumps(stub)))
            page.reload()
            expect(page.get_by_role("heading", level=1, name="Portfolio", exact=True)).to_be_visible()
            page.locator("summary", has_text="External accounts").click()
            accounts = panel("External connector accounts")
            mt5 = accounts.locator('[data-connector="mt5"]')
            expect(mt5).to_be_visible(timeout=15000)
            expect(mt5.locator(".prov-demo")).to_have_text("DEMO")
            expect(mt5.get_by_text("Mode: demo", exact=False)).to_be_visible()
            expect(mt5.get_by_role("cell", name="5000.00", exact=True)).to_be_visible()
            expect(accounts.locator('[data-connector="solana"]')).to_have_count(0)
            expect(accounts.locator('[data-connector="paper"]')).to_have_count(0)
            expect(accounts.get_by_text("hidden-wallet", exact=False)).to_have_count(0)
            page.unroute("**/api/trading/connectors")

            self.assertEqual(errors, [])

    def test_journal_csv_export_equals_displayed_rows(self) -> None:
        """Req 13.7: the downloaded CSV parses back to exactly the filtered journal table."""
        require_terminal()
        bundle, license_file = (os.getenv(key) for key in ("AQ_LIGHTWEIGHT_BUNDLE", "AQ_LIGHTWEIGHT_LICENSE"))
        if not bundle or not license_file or find_spec("playwright") is None:
            if os.getenv("AQ_REQUIRE_BROWSER") == "1":
                self.fail("Playwright and verified chart assets required")
            self.skipTest("Playwright and verified chart assets required")
        from playwright.sync_api import expect, sync_playwright

        launch = {"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.getenv("AQ_PLAYWRIGHT_CHANNEL") else {}
        with TemporaryDirectory() as temp, live(Path(temp), ("--bundle", bundle, "--license", license_file)) as (
            origin, token
        ), sync_playwright() as p, p.chromium.launch(**launch) as browser:
            page = browser.new_page(viewport={"width": 1440, "height": 1000}, accept_downloads=True)
            errors: list[str] = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            # A blocked blob: download would surface as a Content Security Policy console error.
            page.on("console", lambda msg: errors.append(msg.text)
                    if msg.type == "error" and "Content Security Policy" in msg.text else None)
            page.goto(origin + "/#" + token)
            expect(page.get_by_role("heading", level=1, name="Trading", exact=True)).to_be_visible()
            headers = {"Origin": origin, "X-AQ-Local": "1", "Content-Type": "application/json"}

            def post(path: str, body: dict) -> dict:
                response = page.request.post(origin + path, headers=headers, data=json.dumps(body))
                self.assertTrue(response.ok, response.text())
                return response.json()

            journal = page.locator("section.panel").filter(
                has=page.get_by_role("heading", level=2, name="Trading journal", exact=True))
            export = journal.get_by_role("button", name="Export journal CSV", exact=True)
            reason = page.locator("#portfolio-journal-export-reason")

            # Empty journal: the export is disabled with a stated reason.
            page.get_by_role("link", name="Portfolio", exact=True).click()
            expect(page.locator("#content")).to_have_attribute("aria-busy", "false", timeout=15000)
            expect(export).to_be_disabled()
            expect(reason).to_have_text("Nothing to export: no journal rows are shown.")
            expect(export).to_have_attribute("aria-describedby", "portfolio-journal-export-reason")

            # Values needing CSV quoting: comma, double quote and line break.
            post("/api/trading/mode", {"mode": "autonomous"})
            for symbol, decision, price, qty, why in [
                ("XAU/USD", "BUY", "2650.00", "0.5", 'csv, "quoted" buy'),
                ("XAU/USD", "SELL", "2700.00", "0.5", "line one\nline two"),
                ("BTC/USDT", "BUY", "60000.00", "0.01", "btc, buy"),
            ]:
                post("/api/trading/signal", {"symbol": symbol, "decision": decision, "price": price, "qty": qty,
                                             "strategy": "S2", "reason": why})
            page.reload()
            expect(page.get_by_role("heading", level=1, name="Portfolio", exact=True)).to_be_visible()
            expect(page.locator("#content")).to_have_attribute("aria-busy", "false", timeout=15000)
            body_rows = journal.locator("tbody tr")
            expect(body_rows).to_have_count(3)

            # Filter to XAU/USD; the export must contain only the displayed rows.
            page.locator("#portfolio-journal-symbol").select_option("XAU/USD")
            expect(body_rows).to_have_count(2)
            expect(export).to_be_enabled()
            expect(reason).to_have_text("Exports the 2 rows shown, exactly as displayed.")
            with page.expect_download() as info:
                export.click()
            download = info.value
            self.assertRegex(download.suggested_filename, r"^azworxquant-paper-journal-\d{8}T\d{6}Z\.csv$")
            target = Path(temp) / "journal.csv"
            download.save_as(target)
            raw = target.read_bytes()
            self.assertTrue(raw.endswith(b"\r\n"))
            with target.open(newline="", encoding="utf-8") as handle:
                parsed = list(csv.reader(handle))

            displayed_headers = journal.locator("thead th").all_text_contents()
            displayed_cells = body_rows.evaluate_all("rows => rows.map(r => [...r.cells].map(c => c.textContent))")
            self.assertEqual(parsed[0], displayed_headers)
            self.assertEqual(parsed[1:], displayed_cells)
            self.assertEqual({row[2] for row in parsed[1:]}, {"XAU/USD"})
            details = {row[9] for row in parsed[1:]}
            self.assertEqual(details, {'csv, "quoted" buy', "line one\nline two"})
            expect(page.get_by_text("Exported 2 journal rows as CSV.", exact=True)).to_be_visible()

            # A filter set with no matches disables the export again.
            page.locator("#portfolio-journal-side").select_option("SELL")
            page.locator("#portfolio-journal-symbol").select_option("BTC/USDT")
            expect(body_rows).to_have_count(0)
            expect(export).to_be_disabled()
            expect(reason).to_have_text("Nothing to export: no journal rows are shown.")
            self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
