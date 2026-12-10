"""Responsive layout and accessibility audit (Requirements 18.1-18.8).

Iterates every navigation page at 390, 768, 1280 and 1920 CSS pixels against the
live loopback terminal and checks: no horizontal document scroll, wide tables in
focusable named scroll regions, visible labels and resolvable ``aria-describedby``
links on form controls, minimum target sizes, chart accessible names with a
latest-value summary, the Trading Workstation side-by-side and stacking order,
and dialog focus trap, Escape and focus return.

The chart bundle is passed through ``AQ_LIGHTWEIGHT_BUNDLE``/``AQ_LIGHTWEIGHT_LICENSE``
when available so canvas charts are audited too; without it the table fallbacks
are audited. Playwright is optional unless ``AQ_REQUIRE_BROWSER=1``;
``AQ_PLAYWRIGHT_CHANNEL`` selects the browser channel (for example ``msedge``).
"""

from __future__ import annotations

from importlib.util import find_spec
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_v6_application_shell import CONTEXT_ROUTES, DESTINATIONS
from test_v6_mission18 import live, require_terminal

WIDTHS = (390, 768, 1280, 1920)
MOBILE_MAX = 760

# Collects layout and accessibility problems on the current page. Returns a list
# of short strings; an empty list means the page passes the audit.
AUDIT = r"""(mobile) => {
    const problems = [];
    const root = document.scrollingElement;
    const shown = node => node.getClientRects().length > 0 &&
        node.checkVisibility({visibilityProperty: true, opacityProperty: false});
    const describe = node => {
        const text = (node.getAttribute('aria-label') || node.textContent || node.id || '').trim();
        return node.tagName.toLowerCase() + (node.className && typeof node.className === 'string'
            ? '.' + node.className.trim().split(/\s+/).join('.') : '') + ' "' + text.slice(0, 40) + '"';
    };
    // Req 18.1: no horizontal document scroll.
    if (root.scrollWidth > root.clientWidth) {
        const wide = [...document.body.querySelectorAll('*')].filter(node => {
            const box = node.getBoundingClientRect();
            return box.right > root.clientWidth + 0.5 && shown(node);
        }).slice(0, 5).map(describe);
        problems.push(`horizontal scroll ${root.scrollWidth}>${root.clientWidth}: ${wide.join(' | ')}`);
    }
    // Req 18.4: every data table sits in a focusable, named, scrollable region.
    for (const table of document.querySelectorAll('#content table')) {
        if (table.closest('.chart') || !shown(table)) continue;
        const wrap = table.closest('.table-wrap');
        if (!wrap) { problems.push('table outside scroll region: ' + describe(table.rows[0] || table)); continue; }
        const overflow = getComputedStyle(wrap).overflowX;
        if (wrap.getAttribute('role') !== 'region' || wrap.tabIndex !== 0 ||
                !(wrap.getAttribute('aria-label') || '').trim() || !['auto', 'scroll'].includes(overflow)) {
            problems.push('table region not focusable/named: ' + describe(wrap));
        }
    }
    // Req 18.6: visible label for every control; help and error text linked by aria-describedby.
    const controls = [...document.querySelectorAll('input:not([type="hidden"]), select, textarea')].filter(shown);
    for (const control of controls) {
        const labelled = [...(control.labels || [])].some(l => l.textContent.trim() && shown(l)) ||
            (control.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean).some(id => {
                const node = document.getElementById(id);
                return node && node.textContent.trim() && shown(node);
            });
        if (!labelled) problems.push('control without visible label: ' + describe(control));
        for (const id of (control.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean)) {
            if (!document.getElementById(id)) problems.push(`dangling aria-describedby ${id}: ` + describe(control));
        }
        const field = control.closest('.field');
        if (field && field.querySelectorAll('input:not([type="hidden"]), select, textarea').length === 1) {
            const ids = (control.getAttribute('aria-describedby') || '').split(/\s+/);
            for (const help of field.querySelectorAll('.field-help, .field-error, [role="alert"]')) {
                if (!help.textContent.trim()) continue;
                if (!help.id || !ids.includes(help.id)) {
                    problems.push('help/error text not described: ' + describe(control) + ' -> ' + describe(help));
                }
            }
        }
    }
    // Req 18.5: 24x24 on desktop, 44x44 at <=760px.
    const minimum = mobile ? 44 : 24;
    const targets = document.querySelectorAll(
        'a[href], button, select, input:not([type="hidden"]), textarea, summary, [role="radio"], [role="tab"]');
    for (const node of targets) {
        if (!shown(node) || node.closest('.chart')) continue;
        let target = node;
        if (node.matches('input[type="checkbox"], input[type="radio"]') && node.closest('label')) {
            target = node.closest('label');
        }
        const box = target.getBoundingClientRect();
        if (box.width + 0.5 < minimum || box.height + 0.5 < minimum) {
            problems.push(`target ${Math.round(box.width)}x${Math.round(box.height)} < ${minimum}: ` + describe(node));
        }
    }
    // Req 18.8: each chart has an accessible name and a text summary of its latest value.
    for (const chart of document.querySelectorAll('#content .chart')) {
        if (!shown(chart)) continue;
        const name = (chart.getAttribute('aria-label') || '').trim();
        const summaries = (chart.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean)
            .map(id => document.getElementById(id)).filter(node => node && node.textContent.trim());
        if (chart.getAttribute('role') !== 'img' || !name || !summaries.length) {
            problems.push(`chart name/summary missing (role=${chart.getAttribute('role')}, ` +
                `name="${name}", summaries=${summaries.length})`);
        }
    }
    return [...new Set(problems)];
}"""

BOXES = """() => Object.fromEntries(['watchlist', 'chart', 'ticket', 'positions', 'orders'].map(name => {
    const box = document.querySelector('#content .ws-' + name).getBoundingClientRect();
    return [name, {left: box.left, right: box.right, top: box.top, bottom: box.bottom}];
}))"""


def _bundle_args() -> tuple[str, ...]:
    bundle = os.environ.get("AQ_LIGHTWEIGHT_BUNDLE")
    license_file = os.environ.get("AQ_LIGHTWEIGHT_LICENSE")
    return ("--bundle", bundle, "--license", license_file) if bundle and license_file else ()


class ResponsiveAccessibilityBrowserTests(unittest.TestCase):
    def setUp(self) -> None:
        require_terminal()
        if find_spec("playwright") is None:
            if os.environ.get("AQ_REQUIRE_BROWSER") == "1":
                self.fail("mandatory browser dependencies unavailable")
            self.skipTest("browser dependencies unavailable")

    def _launch(self, playwright):
        channel = os.environ.get("AQ_PLAYWRIGHT_CHANNEL")
        return playwright.chromium.launch(**({"channel": channel} if channel else {}))

    def test_every_page_at_every_width(self) -> None:
        """Req 18.1, 18.4, 18.5, 18.6 and 18.8 across all pages and widths."""
        from playwright.sync_api import expect, sync_playwright

        with TemporaryDirectory() as tmp, live(Path(tmp), _bundle_args()) as (origin, token), \
                sync_playwright() as playwright, self._launch(playwright) as browser:
            context = browser.new_context(viewport={"width": 1280, "height": 900})
            page = context.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin + "/#" + token)
            expect(page.get_by_role("heading", level=1, name="Trading", exact=True)).to_be_visible()
            pages = [(route, name) for name, route in DESTINATIONS.items()]
            pages += [(route, name) for contexts in CONTEXT_ROUTES.values() for name, route in contexts.items()]
            problems: list[str] = []
            for width in WIDTHS:
                page.set_viewport_size({"width": width, "height": 900})
                for page_id, name in pages:
                    page.evaluate("id => { location.hash = '#' + id; }", page_id)
                    expect(page.get_by_role("heading", level=1, name=name, exact=True)).to_be_visible()
                    page.wait_for_load_state("networkidle")
                    page.wait_for_function("() => !document.querySelector('#content [aria-busy=\"true\"]')",
                                           timeout=15000)
                    page.wait_for_timeout(150)
                    for problem in page.evaluate(AUDIT, width <= MOBILE_MAX):
                        problems.append(f"{width}px {name}: {problem}")
            context.close()
            self.assertEqual(problems, [], "\n" + "\n".join(problems))
            self.assertEqual(errors, [])

    def test_workstation_layout_regions_and_dialogs(self) -> None:
        """Req 18.2, 18.3, 18.4 and 18.7 on the Trading Workstation."""
        from playwright.sync_api import expect, sync_playwright

        with TemporaryDirectory() as tmp, live(Path(tmp), _bundle_args()) as (origin, token), \
                sync_playwright() as playwright, self._launch(playwright) as browser:
            context = browser.new_context(viewport={"width": 1280, "height": 900})
            page = context.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin + "/#" + token)
            page.get_by_role("link", name="Trading", exact=True).click()
            expect(page.get_by_role("heading", level=1, name="Trading", exact=True)).to_be_visible()
            page.get_by_role("button", name="Orders", exact=True).click()
            # Zero orders render an empty state (Req 4.2); seed one semi-auto paper intent so
            # the orders table region exists for the Req 18.4 check below.
            orders_panel = page.locator("#content .ws-orders")
            expect(orders_panel.get_by_text("No paper orders or intents yet.")).to_be_visible()
            expect(orders_panel.get_by_role("region", name="Paper orders and intents")).to_have_count(0)
            page.get_by_role("radio", name="Semi-auto", exact=True).click()
            expect(page.get_by_role("radio", name="Semi-auto", exact=True)).to_have_attribute("aria-checked", "true")
            page.get_by_role("button", name="BUY", exact=True).click()
            expect(page.get_by_role("region", name="Paper orders and intents")
                   .get_by_text("PENDING_APPROVAL", exact=True)).to_be_visible()

            # Req 18.2: at >=1280 the Watchlist, chart and Order_Ticket share one row, left to right.
            for width in (1280, 1920):
                page.set_viewport_size({"width": width, "height": 900})
                box = page.evaluate(BOXES)
                self.assertEqual({round(box[n]["top"]) for n in ("watchlist", "chart", "ticket")},
                                 {round(box["chart"]["top"])}, (width, box))
                self.assertLessEqual(box["watchlist"]["right"], box["chart"]["left"], (width, box))
                self.assertLessEqual(box["chart"]["right"], box["ticket"]["left"], (width, box))

            # Req 18.3: below 1024 the panels stack chart, ticket, watchlist, positions, orders.
            for width in (390, 768):
                page.set_viewport_size({"width": width, "height": 900})
                box = page.evaluate(BOXES)
                order = ["chart", "ticket", "watchlist", "orders"]
                for upper, lower in zip(order, order[1:]):
                    self.assertLessEqual(box[upper]["bottom"], box[lower]["top"], (width, upper, lower, box))
                self.assertEqual(len({round(box[n]["left"]) for n in order}), 1, (width, box))

            # Req 18.4: a wide table region takes keyboard focus and scrolls horizontally.
            page.set_viewport_size({"width": 390, "height": 844})
            region = page.get_by_role("region", name="Paper orders and intents")
            region.focus()
            self.assertTrue(region.evaluate("node => document.activeElement === node"))
            if region.evaluate("node => node.scrollWidth > node.clientWidth"):
                page.keyboard.press("ArrowRight")
                page.wait_for_function("name => document.querySelector(`[aria-label='${name}']`).scrollLeft > 0",
                                       arg="Paper orders and intents")

            # Req 18.7: focus trap, Escape and focus return, at desktop and mobile widths.
            page.locator("summary", has_text="Account tools").click()
            for width, trigger in ((1280, page.get_by_role("button", name="Reset paper account…", exact=True)),
                                   (390, page.locator("#top-actions").get_by_role(
                                       "button", name="Emergency Stop", exact=True))):
                page.set_viewport_size({"width": width, "height": 900})
                trigger.click()
                dialog = page.get_by_role("alertdialog")
                expect(dialog).to_be_visible()
                expect(dialog).to_have_attribute("aria-modal", "true")
                self.assertTrue(dialog.get_by_role("button", name="Cancel", exact=True)
                                .evaluate("node => document.activeElement === node"))
                inside = "document.querySelector('[role=alertdialog]').contains(document.activeElement)"
                count = dialog.locator("button, input").count()
                for key in ["Tab"] * (count + 2) + ["Shift+Tab"] * (count + 2):
                    page.keyboard.press(key)
                    self.assertTrue(page.evaluate(inside), (width, key))
                page.keyboard.press("Escape")
                expect(page.locator(".dialog-backdrop")).to_have_count(0)
                self.assertTrue(trigger.evaluate("node => document.activeElement === node"), width)
                self.assertTrue(page.evaluate("document.scrollingElement.scrollWidth <= "
                                              "document.scrollingElement.clientWidth"))
            context.close()
            self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
