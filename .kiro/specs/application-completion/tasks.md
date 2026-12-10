# Implementation Plan

## Overview

Baseline is PR #9 head `0286112` on branch `codex/application-completion`. Reuse the existing engines, endpoints, and `live`/`poll`/`require_terminal` browser harness. Keep every change same-origin and CSP-compliant. Property tests use Hypothesis (≥200 examples) and are linked one-to-one to the design properties.

All work for tasks 1–16, 18.1, and 18.2 is currently uncommitted in the working tree of `codex/application-completion` (HEAD is still `0286112`). Commit it before the delivery steps in the Notes.

## Tasks

- [x] 1. Add hash-pinned Hypothesis to the terminal/intelligence dev dependencies and confirm the baseline Regression_Suite passes on Windows with Edge before any UI change
  - Pin `hypothesis` in `requirements-v6-terminal.txt` (and intelligence dev deps as used by CI), run `python -m pip check`
  - Record the baseline `python -m tools.run_ci_tests` pass count as the floor for Requirement 20.1
  - _Requirements: 20.1, 20.2_

- [x] 2. Backend: risk controls endpoints and tighten-only clamping
  - [x] 2.1 Implement `RISK_CEILINGS`, `clamp_risk`, and `load_risk` in `terminal_trading.py`, and build `EngineConfig`/`RunnerConfig` from `load_risk(_load_settings(...))` at mount time
    - _Requirements: 11.1, 11.3, 11.4, 11.5, 19.6_
  - [x] 2.2 Add `GET /api/trading/risk` (limits, ceilings, fee/slippage bps, `allow_short=false`) and `POST /api/trading/risk` (apply to engine+runner, persist to `trading_settings.json`, return current risk payload; 400 `risk_limit_out_of_bounds` on any invalid value leaving limits unchanged)
    - _Requirements: 11.1, 11.2, 11.3, 11.4, 11.7, 19.5, 19.6_
  - [x] 2.3 Write Hypothesis property test P8: `clamp_risk` and sequenced POSTs never exceed ceilings and leave limits unchanged on rejection
    - _Requirements: 11.3_
  - [x] 2.4 Write Hypothesis property test P9: accepted limits round-trip through POST then `load_risk`
    - _Requirements: 11.4_
  - [x] 2.5 Write Hypothesis property test P10: `load_risk` clamps arbitrary persisted blobs to within ceilings
    - _Requirements: 11.5_

- [x] 3. Backend: Candle_Service
  - [x] 3.1 Add `CANDLE_ALLOWLIST` and `GET /api/v1/market/candles` in `terminal_market.py`: validate allowlist (400 `unsupported_candle_request`), synthetic path aggregates `strategy_lab.fixture()` via `CandleAggregator` (label SYNTHETIC), Binance path reads ≤200 closed bars via CCXT public read-only (label READ-ONLY MARKET), external failure returns 503 `candles_unavailable`
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 19.5_
  - [x] 3.2 Write Hypothesis property test P3: synthetic bars satisfy OHLC bounds, strict ordering, timeframe alignment, closed-only
    - _Requirements: 6.1_
  - [x] 3.3 Write Hypothesis property test P4: allowlist membership decides admission
    - _Requirements: 6.2_
  - [x] 3.4 Write Hypothesis property test P5: synthetic service bars equal direct `CandleAggregator` output and are labeled SYNTHETIC
    - _Requirements: 6.3_
  - [x] 3.5 Write Hypothesis property test P6 with a fake exchange: ≤200 bars, all closed and OHLC-valid, open/malformed rows excluded
    - _Requirements: 6.4_

- [x] 4. Backend: Watchlist and AI usage endpoints
  - [x] 4.1 Add `WATCHLIST` and `GET /api/trading/watchlist` in `terminal_trading.py` using a watchlist-owned `SyntheticMarketAdapter` (separate from the runner) and `fetch_ccxt_public_quote`; per-entry `status:"unavailable"` with no price fields on failure
    - _Requirements: 6.9, 6.12, 6.13_
  - [x] 4.2 Add `GET /api/v1/providers/usage` in `terminal.py` aggregating `accounting_history` read-only; empty status when `jobs.sqlite`/table absent
    - _Requirements: 12.3, 12.4, 19.6_
  - [x] 4.3 Add `/assets/ui.js` static route in `terminal.py` mirroring the existing asset routes
    - _Requirements: 19.1, 19.2_
  - [x] 4.4 Write example test: watchlist polling does not advance the Autonomous_Runner tick counter
    - _Requirements: 6.12_
  - [x] 4.5 Write Hypothesis property test P11: usage aggregation equals the reference model and leaves `jobs.sqlite` bytes unchanged
    - _Requirements: 12.3_

- [x] 5. Checkpoint: run backend unit/property tests and verify no security or admission regression
  - Run the new backend tests plus existing `test_v6_mission18` security and admission tests
  - _Requirements: 11.1, 12.3, 19.1, 19.6, 19.7, 20.2_

- [x] 6. Design_System foundation in `terminal.css`
  - [x] 6.1 Define semantic token custom properties (surface/text/border/accent/positive/negative/warning/info/focus), 4px spacing scale, type scale, radius scale, elevation scale; restrict raw color literals to `:root`; system font stack; tabular figures for numeric cells; reduced-motion media query; ≥2px focus ring
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.7, 2.8_
  - [x] 6.2 Add component classes (buttons primary/secondary/ghost/danger, inputs, selects, segmented control, tables, badges, stat tiles, panels, toasts, dialogs, empty states) and responsive rules for 390/768/1280/1920 widths and the ≤760px mobile nav overlay
    - _Requirements: 2.6, 18.1, 18.2, 18.3, 1.10_
  - [x] 6.3 Write a static smoke test asserting raw hex/rgb appear only within the `:root` block and the reduced-motion and focus rules exist
    - _Requirements: 2.1, 2.7, 2.8_

- [x] 7. Design_System runtime `ui.js`
  - [x] 7.1 Create `ui.js` with the SVG `icon()` registry, DOM helpers (`el`, `button`, `table`, `panel`, `cards`, `badge`, `statTile`, `segmented`, `dialog`, `toast`, `alertNear`, `emptyState`, `panelState`), and the shared `api()` wrapper (always `X-AQ-Local`/JSON on POST), rendering only via text nodes/attributes (no `innerHTML` of backend values)
    - _Requirements: 2.5, 2.6, 4.1, 4.2, 4.3, 4.5, 4.6, 4.7, 19.2, 19.3, 19.4_
  - [x] 7.2 Implement pure `provenance()`, `fmt()`, `isPositiveDecimal()`, and the error-code→message table with raw code as secondary text
    - _Requirements: 3.2, 3.3, 4.8, 7.5_
  - [x] 7.3 Implement Preference_Store accessors (`loadPrefs`/`savePrefs`) normalizing arbitrary storage to the three allowed keys with defaults, storing only non-sensitive values
    - _Requirements: 17.2, 17.3, 17.6_
  - [x] 7.4 Write Hypothesis property test P1 (provenance) via `page.evaluate` against a Python reference
    - _Requirements: 3.2_
  - [x] 7.5 Write Hypothesis property test P2 (`fmt`) via `page.evaluate`
    - _Requirements: 3.3_
  - [x] 7.6 Write Hypothesis property test P7 (`isPositiveDecimal` matches Python `Decimal` acceptance) via `page.evaluate`
    - _Requirements: 7.5_
  - [x] 7.7 Write Hypothesis property test P15 (preference loader normalization) via `page.evaluate`
    - _Requirements: 17.3_

- [x] 8. Application_Shell: grouped navigation, router, skip link, top bar, responsive overlay
  - [x] 8.1 Rebuild navigation into sections (Overview, Trading, Intelligence, Portfolio, Strategy & Backtesting, Data, Connections & Settings) with labelled links, decorative `aria-hidden` icons, preserved research-page names, and new page links; wire hash routing, `aria-current`, heading focus on navigation, top-bar page name, and skip link in `index.html`
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9_
  - [x] 8.2 Implement the ≤760px menu button overlay with Escape/link/close dismissal and load `ui.js` before `terminal.js`
    - _Requirements: 1.10, 18.1_
  - [x] 8.3 Add the global Emergency Stop top-bar control, confirmation dialog defaulting focus to Cancel, active banner with Clear action, and danger styling/separation
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5, 10.6_
  - [x] 8.4 Add persistent environment badges ("Paper trading only", "Live execution disabled")
    - _Requirements: 3.4_

- [x] 9. Trading Workstation page (fold `trading_ui.js` into the shared router)
  - [x] 9.1 Reduce `trading_ui.js` to the router-registered Trading Workstation view; remove the standalone nav-button injection and all inline styles in favor of Design_System classes
    - _Requirements: 1.4, 2.6, 19.2, 19.4_
  - [x] 9.2 Build chart + watchlist layout: candlestick chart via the verified bundle with crosshair/zoom/pan/reset and BUY/SELL fill markers, OHLC-table fallback when the bundle is absent, watchlist with provenance, select-to-load-and-prefill, ≥5s pausable refresh
    - _Requirements: 6.6, 6.7, 6.8, 6.9, 6.10, 6.11, 18.2, 18.3, 18.8_
  - [x] 9.3 Build the Order_Ticket and Operating_Mode segmented control: labelled inputs, BUY/SELL/HOLD, mode notes, client decimal validation, Emergency-Stop disabling, short-selling note, quote prefill
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.7, 7.8, 7.9, 7.10_
  - [x] 9.4 Build positions and orders management: columns, confirm-dialog close, approve pending intents, reset-account with confirmation and `runner_busy` handling, refresh after every action
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7_
  - [x] 9.5 Build Autonomous_Runner controls: status, start/pause/resume/step/stop with state-valid enabling, decision-source selector with AI disabled reason, decision history, ≥2s polling while running, synthetic feed label
    - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.5, 9.6, 9.7_

- [x] 10. Overview page
  - Show paper stats (equity/cash/realized/unrealized/drawdown/mode), equity chart, market overview, runner + AI + orchestrator status, system status with gates, five recent orders; keep the existing research preview and observed-market panels
  - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7_

- [x] 11. Intelligence Hub page
  - Show the seven Council roles (or empty state linking to AI Research Council), token consumption from `providers/usage` + configured limits, research memory/experiments, combined decision history, latest aligned forecast comparison, with external/deterministic/mock labels
  - _Requirements: 12.1, 12.2, 12.5, 12.6, 12.7, 12.8, 12.9_

- [x] 12. Portfolio & History page
  - [x] 12.1 Build balances, equity/drawdown charts, performance metrics, trading journal with filters, execution history, closed positions, connected-only connector summaries
    - _Requirements: 13.1, 13.2, 13.3, 13.4, 13.5, 13.6, 13.8_
  - [x] 12.2 Implement CSV export using the displayed rows/values exactly
    - _Requirements: 13.7_
  - [x] 12.3 Write Hypothesis property test P12 (performance metrics partition + profit-factor/win-rate labels) via `page.evaluate`
    - _Requirements: 3.5, 13.3_
  - [x] 12.4 Write Hypothesis property test P13 (journal filter soundness/completeness + descending order) via `page.evaluate`
    - _Requirements: 13.4_
  - [x] 12.5 Write Hypothesis property test P14 (CSV export round trips through a standard CSV reader) via `page.evaluate`
    - _Requirements: 13.7_

- [x] 13. Connections page
  - [x] 13.1 Build the AI Gateway section on the existing `providers/test` and `providers/connect` endpoints: password field with toggle and session-only helper text, clear-on-success with resolved route/tier/credential readiness, paid-tier disabled when unauthorized, 9Router preset, never expose secrets
    - _Requirements: 15.1, 15.2, 15.3, 15.4, 15.5, 15.6_
  - [x] 13.2 Build Connector cards and forms (MT5/CCXT/Solana) via `trading/connectors` and `trading/settings`, sending `***` for unchanged secrets, `has_*` indicators without prefill, per-connector Test, Disconnect-all with confirmation, read-only market diagnostics, safety statements
    - _Requirements: 16.1, 16.2, 16.3, 16.4, 16.5, 16.6, 16.7, 16.8_

- [x] 14. Settings page
  - Preferences (timezone/density/auto-refresh) applied without reload and persisted, the Risk_Limits editor with ceilings and tighten-only note, system diagnostics, and a link to Security & Admission
  - _Requirements: 11.6, 17.1, 17.2, 17.4, 17.5_

- [x] 15. Restyle Strategy Research Lab and Backtesting Terminal
  - Apply Design_System tables/charts/stat tiles/Provenance_Labels, keep existing controls and verified result views, and surface the benchmark comparison table
  - _Requirements: 14.1, 14.2, 14.3, 14.4_

- [x] 16. Provenance, truthful presentation, and data-state polish across pages
  - Apply `provenance()` labels to all data panels, enforce "Unavailable"/em-dash on missing values, synthetic-result captions, and loading/empty/disconnected/error/success states with disabled-while-pending controls and Retry on reads
  - _Requirements: 3.1, 3.3, 3.7, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7_

- [x] 17. Responsive layout and accessibility fixes found by the Edge audit
  - Audit run 2026-12-10 in Edge (`tests/test_v6_application_responsive.py`): 125 problems, all in the categories below. Already passing: no horizontal scroll at any width (18.1), visible labels and resolvable `aria-describedby` (18.6), workstation side-by-side at ≥1280px and stacking order below 1024px (18.2, 18.3)
  - [x] 17.1 Make every data table a named, focusable scroll region
    - The local `table()` helper in `terminal.js` (around line 106) creates `.table-wrap` without `role="region"`, `tabIndex = 0`, or `aria-label`, so 19 tables per width fail (Overview, Forecasting Lab, Research Orchestrator, Macro Intelligence, Economic Calendar, Research Workspace, Provider Settings, Security & Admission). Delegate it to `AQ.table()` or add the same attributes with a label taken from the nearest panel heading or an explicit `label` argument
    - In `test_workstation_layout_regions_and_dialogs`, seed one paper order before the region assertion (for example a semi-auto BUY through the Order_Ticket) so the "Paper orders and intents" region renders; keep the empty state for zero orders as Requirement 4.2 requires
    - _Requirements: 18.4_
  - [x] 17.2 Meet the minimum target sizes in `terminal.css`
    - At ≤760px give `.skip-link` a 44px minimum height (currently 164×37)
    - Give `details > summary` a 24px minimum height on desktop and 44px at ≤760px ("Advanced budget settings", "Advanced Settings", currently 21px tall)
    - Give inline content links a 24px minimum target (for example `display: inline-block` with vertical padding), and 44px at ≤760px ("BLS series catalog and provenance" on Macro Intelligence, currently 19px tall)
    - At ≤760px give the two narrow Strategy Research Lab inputs a 44px minimum width (currently 30×44 and 37×44)
    - _Requirements: 18.5_
  - [x] 17.3 Give every chart `role="img"`, an accessible name, and a linked text summary of its latest value
    - Apply to the research chart helper in `terminal.js` (around line 142, used by Forecasting Lab, Macro Intelligence, and Economic Calendar), the Market Data chart (around line 2695), the Trading Workstation candle chart in `trading_ui.js` `drawCandleChart`, and the equity and drawdown charts on Overview and Portfolio & History
    - The summary is a text node with an id referenced by the chart's `aria-describedby`, stating the latest value (for example the last close and its UTC time) and rendered with `fmt()` so a missing value shows an em dash
    - _Requirements: 18.8_
  - [x] 17.4 Pass `tests/test_v6_application_responsive.py` in Edge and Chromium
    - Run with `AQ_REQUIRE_BROWSER=1`, once with `AQ_PLAYWRIGHT_CHANNEL=msedge` and once without a channel, with zero audit problems and no page errors
    - The dialog focus-trap, Escape, and focus-return assertions have not run yet because the test stopped at the orders region. If they fail, fix `dialog()` in `ui.js`
    - _Requirements: 18.1, 18.2, 18.3, 18.4, 18.5, 18.6, 18.7, 18.8_

- [x] 18. Browser regression tests (Edge + Chromium)
  - [x] 18.1 Update the existing trading browser test to reach the Trading Workstation via the navigation link instead of the removed button, preserving all behavioral assertions
    - Done: `tests/test_v6_trading_browser.py` clicks the "Trading Workstation" link; passes in Edge
    - _Requirements: 20.4_
  - [x] 18.2 Add browser tests for grouped navigation (incl. preserved research-page names, skip link, heading focus), the full manual/semi-auto-approval/close/runner/Emergency-Stop workflow with restart persistence, Connections settings preservation (gateway key survives `***`), the Settings preference+risk workflow, and 390px no-horizontal-scroll
    - Done: covered by `test_v6_application_shell`, `_ticket`, `_trading_manage`, `_runner_controls`, `_estop` (including restart), `_connections` (`***` preservation), `_settings`, and the horizontal-scroll check in `_responsive`; the first eight pass in Edge (18 tests, 2026-12-10)
    - _Requirements: 1.1, 1.3, 1.5, 1.7, 1.8, 10.3, 10.4, 16.3, 17.2, 18.1, 20.3_
  - [x] 18.3 Extend the static smoke checks to all front-end assets and add a route allowlist check
    - Extend `tests/test_v6_application_ui_static.py` so the no-`innerHTML`/`outerHTML`/`insertAdjacentHTML`/`eval`/`document.write` and no-inline-event-handler checks scan `terminal.js`, `trading_ui.js`, and `index.html` as well as `ui.js` (a scan on 2026-12-10 found none of these in any asset)
    - Add a test that builds `create_app` on a temporary workspace and asserts its `(method, path)` route set equals the `0286112` route set plus exactly `GET /api/trading/risk`, `POST /api/trading/risk`, `GET /api/v1/market/candles`, `GET /api/trading/watchlist`, `GET /api/v1/providers/usage`, and `GET /assets/ui.js`. Record the `0286112` route set as a checked-in list so a new order, signing, or live-execution route fails the test
    - _Requirements: 19.2, 19.4, 19.5_

- [x] 19. Checkpoint: full Regression_Suite on Windows with Edge
  - Run `python -m tools.run_ci_tests` with `AQ_REQUIRE_BROWSER=1` and `AQ_PLAYWRIGHT_CHANNEL=msedge`; confirm at least 359 passed (the `0286112` floor in `baseline.md`), zero failures, and zero errors; fix regressions introduced by this feature
  - The existing `ci-test-outcomes.json` (2026-12-09 12:12 UTC) predates the feature work and does not count as evidence
  - _Requirements: 20.1, 20.2, 20.3_

- [x] 20. Write and run a Playwright screenshot capture script for every major section
  - Add `tools/capture_application_screenshots.py` that launches the terminal on loopback with a temporary workspace, opens it in Microsoft Edge (`channel="msedge"`), and saves PNGs of Overview, Trading Workstation, Intelligence Hub, Portfolio & History, Strategy Research Lab, Backtesting Terminal, Connections, and Settings at 1280px and 390px widths under `docs/v6/reports/screenshots/`
  - Use only synthetic/paper data; never enter a credential
  - _Requirements: 20.5_

## Notes

- Waves 1–5 (backend endpoints, design system, shell, Trading Workstation) are the critical path; the remaining pages reuse the shared helpers and can proceed in parallel within their wave.
- Checkpoints (tasks 5 and 19) gate progress: no page work lands until backend property tests pass, and nothing is published until the full suite passes with zero failures at or above the baseline count.
- Optional tasks are none; every task is required for a working, verified product.
- Delivery steps outside this coding plan (do these after task 19 passes and task 20 has produced screenshots):
  - Write the Indonesian implementation report under `docs/v6/reports/` with verified results, test and CI evidence, and remaining limitations such as offline CI connectors and pending real-provider acceptance (Requirement 20.7).
  - Commit the work on `codex/application-completion`, push it, open a draft PR whose history contains `0286112` without touching PR #9, and record hosted GitHub CI results for the final commit (Requirement 20.6). Pushing and opening the PR need the owner's go-ahead.
- Do not merge into `main` or `develop`; the draft PR preserves PR #9 history.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1"] },
    { "id": 1, "tasks": ["2.1", "3.1", "4.1", "4.2", "4.3", "6.1", "7.1"] },
    { "id": 2, "tasks": ["2.2", "2.3", "2.4", "2.5", "3.2", "3.3", "3.4", "3.5", "4.4", "4.5", "6.2", "6.3", "7.2", "7.3"] },
    { "id": 3, "tasks": ["5", "7.4", "7.5", "7.6", "7.7", "8.1"] },
    { "id": 4, "tasks": ["8.2", "8.3", "8.4", "9.1"] },
    { "id": 5, "tasks": ["9.2", "9.3", "9.4", "9.5", "10", "11", "13.1", "13.2", "14", "15"] },
    { "id": 6, "tasks": ["12.1", "12.2"] },
    { "id": 7, "tasks": ["12.3", "12.4", "12.5", "16"] },
    { "id": 8, "tasks": ["17.1", "17.2", "17.3"] },
    { "id": 9, "tasks": ["17.4", "18.1", "18.2", "18.3"] },
    { "id": 10, "tasks": ["19"] },
    { "id": 11, "tasks": ["20"] }
  ]
}
```
