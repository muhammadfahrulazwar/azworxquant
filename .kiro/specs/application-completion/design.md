# Design Document

## Overview

C — Application unifies the AzworxQuant loopback web client into one professional dark trading workstation on top of the verified Intelligence (A) and paper Trading (B) backends. The work is overwhelmingly front-end: a new design system, a grouped application shell, and new pages (Trading Workstation, Intelligence Hub, Portfolio & History, Connections, Settings) built from the same vanilla-JS, same-origin, CSP-compliant assets already served by `terminal.py`.

Backend work is deliberately small: five read-mostly endpoints the UI needs, all additive, none introducing an order route or loosening a control.

### Key decisions

1. **Reuse the existing asset pipeline, not a framework.** The terminal serves three static files (`terminal.css`, `terminal.js`, `trading_ui.js`) under a strict CSP (`script-src 'self'`, no `unsafe-inline`). A build step or npm framework would break the CSP, the asset-checksum release manifest, and the offline guarantee. We keep plain ES modules-free scripts and a single stylesheet, refactored into a design system and a page router.

2. **One client router, absorb the trading page.** Today `terminal.js` renders research pages and `trading_ui.js` injects a separate nav button and renders the workstation with inline styles. We fold the Trading Workstation into the same `pages`/`views` router and shared component helpers, and remove inline styles (CSP already forbids inline event handlers; we also eliminate `style=""` strings in favor of classes). The separate nav button is replaced by a first-class navigation link named "Trading Workstation" so existing assertions that click that name keep working.

3. **Additive, read-mostly backend.** New endpoints: `GET/POST /api/trading/risk`, `GET /api/v1/market/candles` (Candle_Service), `GET /api/trading/watchlist`, `GET /api/v1/providers/usage`. Only `POST /api/trading/risk` writes, and only to the workspace `trading_settings.json`. The usage endpoint opens `jobs.sqlite` read-only via the existing `accounting_history` helper. The candle service reuses `CandleAggregator` and the existing CCXT public read-only adapter.

4. **Truthful presentation by construction.** A single `provenance()` mapping function and a single `fmt()` formatter are the only ways values reach the DOM. Both are pure and property-tested, so the UI cannot silently invent a price or mislabel a synthetic value as real.

5. **Tighten-only risk.** Risk limits load from settings clamped to shipped ceilings, and the POST validator rejects any value above its ceiling. There is no path, UI or API, to raise a limit beyond the shipped default or to enable short selling.

### What is explicitly out of scope

Rebuilding Paper_Engine, Autonomous_Runner, the AI gateway, the orchestrator, or any admission gate; any real-money order route; blockchain signing; persisted credentials; destructive migrations; deployment; merges into `main`/`develop`.

## Architecture

```mermaid
flowchart TD
  subgraph Client["Workstation_App (same-origin static assets)"]
    Shell["Application_Shell\nrouter, nav, top bar, Emergency Stop"]
    DS["Design_System\ntokens, icons, components (terminal.css + ui.js helpers)"]
    Prov["provenance() + fmt()\n(pure, property-tested)"]
    Pages["Pages: Overview, Trading, Intelligence Hub,\nPortfolio, Strategy/Backtesting, Connections, Settings,\n+ existing research pages"]
    Prefs["Preference_Store (localStorage)\nnon-sensitive display prefs"]
  end

  subgraph Backend["Terminal_Backend (FastAPI, loopback)"]
    Guard["middleware guard (unchanged)\nhost/origin/X-AQ-Local/CSP/cookie"]
    Trade["terminal_trading.py\n+ /api/trading/risk\n+ /api/trading/watchlist"]
    Market["terminal_market.py\n+ /api/v1/market/candles"]
    Prov2["terminal.py\n+ /api/v1/providers/usage"]
    Existing["existing routes (unchanged)"]
  end

  subgraph Engines["Reused engines (unchanged)"]
    PE["Paper_Engine (SQLite)"]
    AR["Autonomous_Runner"]
    CA["CandleAggregator + strategy_lab.fixture()"]
    CCXT["CCXT public read-only adapter"]
    Ledger["jobs.sqlite broker_reservations (read-only)"]
  end

  Shell --> Pages --> Prov --> DS
  Pages -->|fetch JSON, X-AQ-Local| Guard
  Guard --> Trade & Market & Prov2 & Existing
  Trade --> PE & AR
  Market --> CA & CCXT
  Prov2 --> Ledger
  Pages --> Prefs
```

### Request and safety flow (unchanged middleware)

Every page read is a same-origin `GET`; every action is a `POST` carrying `Content-Type: application/json` and `X-AQ-Local: 1` under a session cookie. The existing middleware host/origin/body-size/CSP checks are untouched. New endpoints register inside the same `create_app` app so they inherit the guard.

## Components and Interfaces

### Front-end module layout

The current single `terminal.js` grows into logically separated sections within the same CSP-served files (no bundler). To keep the asset set and release manifest stable we use three served scripts:

- `terminal.css` — Design_System tokens and component classes (expanded, raw colors only in `:root`).
- `ui.js` (new served asset) — Design_System runtime: `icon()` registry, DOM helpers (`el`, `button`, `table`, `panel`, `cards`, `badge`, `statTile`, `dialog`, `toast`, `segmented`, `emptyState`), `provenance()`, `fmt()`, `api()`, UI_State helpers, Preference_Store accessors, chart helpers.
- `terminal.js` — Application_Shell router plus all page `views`, importing globals defined by `ui.js` (load-order via `<script defer>` sequence, same pattern as today's `charts.js`→`terminal.js`).
- `trading_ui.js` — retained file, reduced to re-export the Trading Workstation `view` through the shared router (kept so the served-asset list and any references remain valid); the standalone nav-button injection is removed.

`index.html` adds the `ui.js` `<script defer>` before `terminal.js` and a skip link. `terminal.py` gains a `/assets/ui.js` route mirroring the existing static routes.

#### Core pure helpers (ui.js)

```
provenance(record) -> one of
  "SYNTHETIC" | "PAPER" | "DEMO" | "TESTNET" | "READ-ONLY MARKET" | "UNAVAILABLE"
  Rules (first match wins):
    - record.synthetic === true                      -> SYNTHETIC
    - source/provenance starts "synthetic"           -> SYNTHETIC
    - record.scope === "paper" or source "paper"     -> PAPER
    - connector mode "demo"                           -> DEMO
    - connector mode "testnet"                        -> TESTNET
    - source contains "binance"/"ccxt"/"mt5" readonly
      or scope "market"                               -> READ-ONLY MARKET
    - otherwise                                       -> UNAVAILABLE

fmt(value) -> string
    - value == null or value === ""                   -> "—"
    - typeof number (finite)                          -> locale string, tabular
    - number non-finite                               -> "—"
    - otherwise                                        -> String(value)
```

`provenance()` returns exactly one label and never returns SYNTHETIC for a record whose `synthetic` field is strictly `false` and whose source/scope is a market/connector source; `fmt()` never emits a fabricated numeric default.

#### Shared `api()` and UI_State

`api(path, body?)` already exists; it stays the single fetch wrapper, always attaching the local headers for POST and parsing JSON. New additions: a `panelState(node, state, opts)` helper setting `aria-busy`, rendering loading/empty/disconnected/error blocks with a Retry button that re-invokes the stored read thunk, and a `toast(msg)`/`alertNear(node,msg)` pair for success/failure.

### Backend endpoints (new)

#### Risk controls — `terminal_trading.py`

```python
# Risk ceilings are the shipped EngineConfig/RunnerConfig defaults.
RISK_CEILINGS = {
    "max_drawdown_pct": Decimal("15.0"),
    "max_position_pct": Decimal("25.0"),
    "max_aggregate_exposure_pct": Decimal("100.0"),
    "stop_loss_pct": Decimal("0.015"),
    "take_profit_pct": Decimal("0.03"),
}

def clamp_risk(raw: Mapping[str, str]) -> dict[str, Decimal]:
    """Return accepted limits or raise ValueError('risk_limit_out_of_bounds').
    A value is accepted iff finite, > 0, and <= its ceiling."""

def load_risk(settings: Mapping) -> dict[str, Decimal]:
    """For each key use the persisted value iff finite and 0 < v <= ceiling,
    else the ceiling. Never returns a value above its ceiling."""

@app.get("/api/trading/risk")   # current limits + ceilings + fee/slippage bps + allow_short=False
@app.post("/api/trading/risk")  # body: {limit: "decimal-string", ...}; 400 risk_limit_out_of_bounds on any invalid
```

`POST` applies accepted values to `engine.config` and `runner.config`, writes them into `trading_settings.json` (alongside existing non-secret keys), and returns the new `GET /api/trading/risk` payload. On startup, `mount_trading` calls `load_risk(_load_settings(...))` and constructs `EngineConfig`/`RunnerConfig` from the clamped values.

#### Candle service — `terminal_market.py`

```python
CANDLE_ALLOWLIST = {
    ("synthetic", "XAU/USD", 1), ("synthetic", "XAU/USD", 5), ("synthetic", "XAU/USD", 15),
    ("binance", "BTC/USDT", 1),
}

@app.get("/api/v1/market/candles")  # params: source, symbol, timeframe(min), limit<=200
# (source,symbol,timeframe) not allowlisted -> 400 unsupported_candle_request
# synthetic -> aggregate strategy_lab.fixture() session via CandleAggregator; label SYNTHETIC
# binance   -> CCXT public read-only OHLCV, keep only closed bars, <=200; label READ-ONLY MARKET
# external failure -> 503 candles_unavailable
```

Each returned bar: `{start_utc, open, high, low, close, provenance}` where every bar satisfies `0 < low <= min(open,close) <= max(open,close) <= high`, strictly increasing `start_utc`, `start_utc` aligned to the timeframe, and `start_utc + timeframe <= observed_now`. The synthetic path is reference-equal to feeding the same fixture quotes directly through `CandleAggregator`.

#### Watchlist — `terminal_trading.py`

```python
WATCHLIST = [("XAU/USD", "synthetic"), ("BTC/USDT", "binance")]

@app.get("/api/trading/watchlist")
# synthetic instrument: a module-local SyntheticMarketAdapter instance (NOT runner's) -> quote
# market instrument: fetch_ccxt_public_quote(...public read-only...)
# per-entry failure -> {symbol, status:"unavailable", error} with no price fields
```

Uses a watchlist-owned `SyntheticMarketAdapter()` so polling never advances the Autonomous_Runner tick counter.

#### Provider usage — `terminal.py`

```python
@app.get("/api/v1/providers/usage")
# jobs.sqlite missing or no broker_reservations -> {"status":"empty","providers":[]}
# else open read-only via accounting_history(...) and aggregate per provider:
#   requests=count, reserved_tokens=sum(tokens),
#   charged_tokens=sum(coalesce(charged_tokens,tokens)),
#   reasoning_tokens=sum(reasoning_tokens),
#   charged_nano_usd=sum(coalesce(charged_nano_usd,cost))
```

Aggregation equals a reference Python model over the same rows. The database is opened read-only; the file is byte-identical before and after.

### Page composition

| Page | Nav section | Primary endpoints | Notes |
|------|-------------|-------------------|-------|
| Overview | Overview | `/api/trading/summary`, `/api/trading/autonomous/status`, `/api/trading/ai-status`, `/api/v1/health`, `/api/v1/security`, `/api/trading/watchlist`, existing orchestrator preview | keeps existing research preview + observed-market panel |
| Trading Workstation | Trading | `/api/v1/market/candles`, `/api/trading/watchlist`, `/api/trading/summary`, `/api/trading/mode`, `/api/trading/signal`, `/api/trading/approve`, `/positions/{id}/close`, `/api/trading/autonomous/*`, `/api/trading/risk` | chart + watchlist + ticket + positions/orders + runner |
| Intelligence Hub | Intelligence | `/api/v1/evidence/*`, `/api/v1/providers`, `/api/v1/providers/usage`, `/api/v1/forecasts/aligned-comparison`, `/api/trading/ai-status`, orchestrator jobs | council, usage, memory, decisions, forecast |
| Portfolio & History | Portfolio | `/api/trading/summary`, `/api/trading/connectors` | journal, performance, CSV export |
| Strategy Research Lab / Backtesting | Strategy & Backtesting | existing endpoints | restyled, Provenance_Labels |
| Connections | Connections & Settings | `/api/v1/providers/*`, `/api/trading/connectors`, `/api/trading/settings`, `/api/trading/credentials/disconnect`, market diagnostics | AI gateway + MT5/CCXT/Solana |
| Settings | Connections & Settings | `/api/trading/risk`, `/api/v1/health` | preferences + risk editor |

Existing research pages (Macro, Economic Calendar, Forecasting, Data Engine, Market Data, Experiment History, Research Workspace, Research Orchestrator, Provider Settings, Security & Admission, AI Research Council) stay in the router under their sections with unchanged accessible names.

## Data Models

### Risk payload (`GET /api/trading/risk`)

```json
{
  "limits": {"max_drawdown_pct": "15.0", "max_position_pct": "25.0",
             "max_aggregate_exposure_pct": "100.0",
             "stop_loss_pct": "0.015", "take_profit_pct": "0.03"},
  "ceilings": {"max_drawdown_pct": "15.0", "max_position_pct": "25.0",
               "max_aggregate_exposure_pct": "100.0",
               "stop_loss_pct": "0.015", "take_profit_pct": "0.03"},
  "fee_bps": "5", "slippage_bps": "2", "allow_short": false
}
```

### Candle (`GET /api/v1/market/candles`)

```json
{"source":"synthetic","symbol":"XAU/USD","timeframe":1,"provenance":"SYNTHETIC",
 "bars":[{"start_utc":"...","open":"2000.00","high":"2000.18","low":"1999.97","close":"2000.01"}]}
```

### Watchlist entry (`GET /api/trading/watchlist`)

```json
{"symbol":"XAU/USD","status":"ok","price":"2650.00","bid":"...","ask":"...",
 "timestamp_utc":"...","source":"synthetic-deterministic-fixture","synthetic":true}
```

### Usage (`GET /api/v1/providers/usage`)

```json
{"status":"verified","providers":[
  {"provider":"gateway","requests":4,"reserved_tokens":9000,"charged_tokens":7249,
   "reasoning_tokens":269,"charged_nano_usd":0}]}
```

### Preference_Store (localStorage key `aq.prefs`)

```json
{"timezone":"UTC","density":"comfortable","autoRefresh":true}
```

Only these three keys with these allowed value sets; any other content is discarded on load.

## Error Handling

- **Backend new endpoints** return the project's existing shape `{"error": code}` with matching HTTP status. New codes: `risk_limit_out_of_bounds` (400), `unsupported_candle_request` (400), `candles_unavailable` (503). Watchlist and usage degrade to per-entry/empty status instead of erroring the whole response.
- **Front-end** maps codes through an extended `errors` table to plain sentences; the raw code shows only as secondary text (Req 4.8). Unknown codes fall back to a generic message plus the code.
- **Reads** use `panelState(...,'error')` with Retry re-invoking the stored read thunk; **actions** use `alertNear` and keep the triggering control disabled only while pending (Req 4.6, 4.7).
- **Integrity failures** from existing endpoints (`artifact_integrity_failed`, `*_unavailable`) keep their current handling.
- **Decimal parsing** on the client mirrors the backend: a shared `isPositiveDecimal(str)` gate; invalid input blocks submission with an inline field error and never reaches the network.

## Testing Strategy

The feature is mostly UI, so most criteria are verified by Playwright browser tests (Chromium in CI plus Microsoft Edge on Windows) and example/integration API tests, reusing the `live`/`poll`/`require_terminal` harness from `test_v6_mission18.py` and the Edge channel selection already in CI. Static "smoke" checks guard CSP and design-system invariants (no `innerHTML` with backend values, raw colors only in `:root`, no inline event handlers, no new order routes).

A focused set of pure, data-transforming behaviors warrants property-based testing. The implementation language is Python (backend) with small pure JS helpers exercised from Python via Playwright `page.evaluate`. We use **Hypothesis** (add to `requirements-v6-terminal.txt`/intelligence dev deps, hash-pinned) with at least 200 examples per property. JS-side properties generate inputs in Python, pass them into `page.evaluate`, and compare against a Python reference model using `Decimal` for money.

Non-property areas and their strategy:
- Shell, pages, dialogs, responsive layout, accessibility, provenance display, states → Playwright example tests.
- Existing research pages/workflows → existing integration browser tests (kept; only the trading nav selector is updated).
- Security guards and admission gates → existing `test_v6_mission18` security tests and admission tests (unchanged).
- Delivery items (screenshots, branch/PR, CI, Indonesian report) → smoke/manual verification.

## Correctness Properties

For each property, N ranges over all generated inputs of the stated kind; libraries run ≥200 iterations.

### Property 1: Provenance label totality and faithfulness

For all records N built from arbitrary combinations of `synthetic ∈ {true,false,absent}`, `source`, `provenance`, `scope`, and connector `mode`, `provenance(N)` returns exactly one of the six labels, and returns `SYNTHETIC` if and only if N indicates synthetic origin (synthetic true or a synthetic source/provenance), never for a record whose `synthetic` is `false` with a market/connector source.

**Validates: Requirements 3.2**

### Property 2: Missing-value formatter never fabricates

For all values N (null, undefined, empty string, finite numbers, non-finite numbers, arbitrary strings), `fmt(N)` returns `"—"` exactly when N is null/undefined/empty/non-finite-number, otherwise a string derived solely from N; it never returns a numeric default for an absent input.

**Validates: Requirements 3.3**

### Property 3: Candle OHLC and ordering invariant

For all allowlisted synthetic requests N (symbol, timeframe, limit), every returned bar satisfies `0 < low ≤ min(open,close) ≤ max(open,close) ≤ high`, consecutive `start_utc` strictly increase, each `start_utc` is aligned to the timeframe boundary, and `start_utc + timeframe ≤ session end`.

**Validates: Requirements 6.1**

### Property 4: Candle allowlist decides admission

For all triples N = (source, symbol, timeframe) drawn from allowlisted and arbitrary values, the request is admitted (no `unsupported_candle_request`) if and only if N is in `CANDLE_ALLOWLIST`.

**Validates: Requirements 6.2**

### Property 5: Synthetic candles equal the reference aggregator

For all allowlisted synthetic timeframes N, the service's bars equal the bars produced by feeding the same verified fixture quotes through `CandleAggregator` directly (reference-model equivalence), and all are labeled `SYNTHETIC`.

**Validates: Requirements 6.3**

### Property 6: Public bars are closed, bounded, and valid

For all generated OHLCV sequences N (including a trailing not-yet-closed bar and malformed rows) served by a fake exchange, the Binance candle path returns at most 200 bars, every returned bar is closed (`start + 60s ≤ observed_now`) and OHLC-valid, and no open or malformed bar is returned.

**Validates: Requirements 6.4**

### Property 7: Client decimal gate matches the engine

For all strings N, `isPositiveDecimal(N)` (client) accepts N if and only if Python `Decimal(N)` is finite and `> 0` (engine acceptance), so the Order_Ticket blocks exactly the inputs the Paper_Engine would reject.

**Validates: Requirements 7.5**

### Property 8: Risk limits never exceed ceilings

For all submitted limit maps N (valid, zero, negative, above-ceiling, non-finite, non-numeric strings, missing keys), `clamp_risk(N)` either returns a map whose every value is finite, `> 0`, and `≤` its ceiling, or raises `risk_limit_out_of_bounds`; and for any sequence of POST submissions, the engine's applied limits are always `≤` the ceilings and unchanged whenever the submission was rejected.

**Validates: Requirements 11.3**

### Property 9: Risk persistence round trip

For all accepted limit maps N, writing N through `POST /api/trading/risk` and reloading via `load_risk(_load_settings(...))` yields exactly N (decimal-equal).

**Validates: Requirements 11.4**

### Property 10: Startup clamps persisted limits

For all persisted settings blobs N (valid, out-of-bounds, missing, wrong types, junk), `load_risk(N)` returns, for each key, the persisted value when it is finite and `0 < v ≤ ceiling`, otherwise the ceiling, and never a value above the ceiling.

**Validates: Requirements 11.5**

### Property 11: Usage aggregation equals the reference model and is read-only

For all generated `broker_reservations` row sets N written to a temp `jobs.sqlite`, `GET /api/v1/providers/usage` returns per-provider aggregates equal to a reference Python summation (requests, reserved tokens, `coalesce(charged_tokens,tokens)`, reasoning tokens, `coalesce(charged_nano_usd,cost)`), and the database file bytes are identical before and after the call.

**Validates: Requirements 12.3**

### Property 12: Performance metrics partition and profit-factor labeling

For all closed-position lists N with arbitrary realized-PnL decimals, the computed metrics satisfy `wins + losses + breakeven = total`, `gross_profit = Σ positive`, `gross_loss = Σ |negative|`, `avg = total_realized / total` (total > 0); profit factor is `gross_profit / gross_loss` when `gross_loss > 0`, the label is "No losing trades" when `gross_loss = 0` and `gross_profit > 0`, and win rate is "No closed trades" when `total = 0`.

**Validates: Requirements 3.5, 13.3**

### Property 13: Journal filter soundness and completeness

For all journal row sets N and filter selections (symbol/side/status/source), every returned row matches all active filters and every row matching all active filters is returned, with output ordered by time descending.

**Validates: Requirements 13.4**

### Property 14: CSV export round trips

For all displayed journal row sets N (including values containing commas, quotes, and newlines), parsing the exported CSV text with a standard CSV reader reproduces exactly the displayed rows and cell values.

**Validates: Requirements 13.7**

### Property 15: Preference loader normalizes arbitrary storage

For all `localStorage` contents N (valid JSON, invalid JSON, wrong types, unknown keys, out-of-set values), the loaded preferences contain exactly the keys `timezone`, `density`, `autoRefresh` with values in their allowed sets, keeping any valid stored value and substituting the default (`UTC`, `comfortable`, `true`) otherwise.

**Validates: Requirements 17.3**

### Mapping of properties to tests

Each property maps one-to-one to a Hypothesis test. Properties 1, 2, 7, 12, 13, 14, and 15 drive a JS helper through `page.evaluate` against a Python reference; Properties 3–6 and 8–11 test backend functions and endpoints directly with an in-process FastAPI or `live` harness and fake adapters where needed.
