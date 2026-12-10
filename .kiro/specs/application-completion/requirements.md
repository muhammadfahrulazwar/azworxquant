# Requirements Document

## Introduction

AzworxQuant V6.1 has a verified Intelligence layer (A) and a verified local paper Trading layer (B). Both are served by the loopback FastAPI terminal (`azworxquant/v6/terminal.py`) with a vanilla-JavaScript front end (`terminal_assets/`). The current front end is a set of research pages plus a bolted-on Trading Workstation that uses inline styles and a separate navigation button.

This feature (C — Application) turns that front end into one professional, dark-first quantitative trading workstation with an original AzworxQuant design system. It reorganizes navigation into Overview, Trading, Intelligence, Portfolio, Strategy and Backtesting, and Connections and Settings, and connects every supported control to existing backend functionality.

Baseline: Draft PR #9, commit `0286112` (`codex/trading-completion`). Work happens on a dedicated branch with a new draft pull request that targets the PR #9 branch history without merging into `main` or `develop`.

Scope boundaries:

- The Intelligence and Trading engines are reused, not rebuilt. Backend changes are limited to small read-only or tighten-only integration endpoints that the UI needs.
- No real-money orders, no new broker order routes, no paid inference without the existing authorization flags, no persisted credentials, no bypass of historical admission gates, no destructive database migrations, no deployment.
- Existing research pages, their accessible names, and their regression tests remain valid.

## Glossary

- **Workstation_App**: The integrated loopback web application served by the AzworxQuant terminal, including the shell, all pages, and their front-end assets.
- **Application_Shell**: The persistent frame of the Workstation_App: sidebar navigation, top bar, environment badges, global Emergency Stop control, and the main content region.
- **Design_System**: The set of AzworxQuant design tokens (color, typography, spacing, radius, elevation, motion), SVG icon set, and shared component styles defined in `terminal.css` and the shared rendering helpers.
- **Terminal_Backend**: The existing FastAPI application created by `create_app` in `azworxquant/v6/terminal.py`, including routes mounted by `terminal_trading.py`, `terminal_market.py`, `terminal_macro.py`, `terminal_strategy.py`, and `terminal_orchestrator.py`.
- **Paper_Engine**: The existing SQLite-backed `PaperTradingEngine` in `azworxquant/v6/paper_engine.py`.
- **Autonomous_Runner**: The existing `AutonomousStrategyRunner` in `azworxquant/v6/autonomous_runner.py`.
- **Trading_Workstation**: The Workstation_App page for charts, watchlist, order ticket, operating mode, positions, orders, runner controls, and risk limits.
- **Order_Ticket**: The Trading_Workstation form that submits BUY, SELL, or HOLD signals to `POST /api/trading/signal`.
- **Operating_Mode**: The Paper_Engine mode: `manual` (signal recorded as result only, no fill), `semi-auto` (order intent awaits operator approval), or `autonomous` (paper fill without approval).
- **Emergency_Stop**: The existing Paper_Engine latch set by `POST /api/trading/emergency-stop` that closes paper positions, cancels pending intents, stops the Autonomous_Runner, and forces `manual` mode until cleared.
- **Risk_Limits**: The Paper_Engine limits `max_drawdown_pct`, `max_position_pct`, and `max_aggregate_exposure_pct`, plus the Autonomous_Runner `stop_loss_pct` and `take_profit_pct`.
- **Risk_Ceiling**: The shipped default value of each Risk_Limit, which acts as the maximum permitted value.
- **Watchlist**: The Trading_Workstation list of allowlisted instruments with their latest quote and Provenance_Label.
- **Candle_Service**: The read-only Terminal_Backend endpoint that returns closed OHLC bars for an allowlisted source, symbol, and timeframe.
- **Usage_Ledger**: The existing `broker_reservations` table in the workspace `jobs.sqlite`, which records AI Gateway reservations and reconciled token and cost usage.
- **Provenance_Label**: A visible text badge that classifies displayed data as exactly one of `SYNTHETIC`, `PAPER`, `DEMO`, `TESTNET`, `READ-ONLY MARKET`, or `UNAVAILABLE`.
- **UI_State**: One of the presentation states `loading`, `empty`, `disconnected`, `error`, or `success` for any asynchronous panel.
- **AI_Gateway**: The OpenAI-compatible gateway (for example 9Router) configured through the existing `/api/v1/providers/*` endpoints and used through `TerminalBroker`.
- **Connector**: One of the existing Trading Gateway connectors: Built-in Paper Account, MT5, CCXT exchange, or Solana RPC.
- **Session_Secret**: A credential held only in the Terminal_Backend process memory (`session_secrets`) and never written to disk or returned in a response.
- **Preference_Store**: Browser `localStorage` entries owned by the Workstation_App for non-sensitive display preferences.
- **Research_Pages**: The existing pages Overview, Research Workspace, Research Orchestrator, Strategy Research Lab, Backtesting Terminal, AI Research Council, Macro Intelligence, Economic Calendar & Event Research, Forecasting Lab, Data Engine Lab, Market Data, Experiment History, Provider Settings, and Security & Admission.
- **Regression_Suite**: The existing test suite run by `python -m tools.run_ci_tests`, including Playwright browser tests in Chromium and Microsoft Edge.

## Requirements

### Requirement 1: Unified application shell and navigation

**User Story:** As an operator, I want one consistent application frame with grouped navigation, so that I can reach every trading and research function without hunting through disconnected pages.

#### Acceptance Criteria

1. THE Application_Shell SHALL group navigation links under the sections Overview, Trading, Intelligence, Portfolio, Strategy & Backtesting, Data, and Connections & Settings.
2. THE Application_Shell SHALL render every navigation entry as a link with a visible text label and a decorative SVG icon marked `aria-hidden="true"`.
3. THE Application_Shell SHALL keep the existing accessible link names of all Research_Pages unchanged.
4. THE Application_Shell SHALL provide navigation links named Trading Workstation, Portfolio & History, Intelligence Hub, Connections, and Settings for the new pages.
5. WHEN the operator selects a navigation link, THE Application_Shell SHALL update the URL hash to the page identifier, set `aria-current="page"` on that link only, and render the page in the main content region.
6. WHEN the Workstation_App loads with a URL hash that matches a page identifier and the session is authenticated, THE Application_Shell SHALL open that page.
7. WHEN a page finishes rendering after navigation, THE Application_Shell SHALL move keyboard focus to the page heading.
8. THE Application_Shell SHALL provide a "Skip to main content" link as the first focusable element.
9. THE Application_Shell SHALL display the current page name in the top bar.
10. WHILE the viewport width is 760 CSS pixels or less, THE Application_Shell SHALL replace the sidebar with a menu button that opens the navigation as an overlay panel and closes it on Escape, on link selection, and on the close button.

### Requirement 2: AzworxQuant design system

**User Story:** As an operator, I want a refined, information-dense dark interface with consistent components, so that I can read market and research data quickly and trust what I see.

#### Acceptance Criteria

1. THE Design_System SHALL define semantic CSS custom properties for surface, text, border, accent, positive, negative, warning, info, and focus colors, and THE Workstation_App SHALL reference those properties instead of raw color values in component styles.
2. THE Design_System SHALL provide normal-size text and background color pairs with a contrast ratio of at least 4.5:1 and non-text control boundaries with a contrast ratio of at least 3:1.
3. THE Design_System SHALL use a system font stack without external font downloads and SHALL render prices, quantities, and monetary values with tabular figures.
4. THE Design_System SHALL define a 4-pixel spacing scale, a type scale, a radius scale, and an elevation scale, and THE Workstation_App SHALL use only those scale values for component spacing, type size, radius, and elevation.
5. THE Design_System SHALL provide one original stroke-based SVG icon set rendered from a single icon registry.
6. THE Design_System SHALL provide shared styles for buttons (primary, secondary, ghost, danger), inputs, selects, segmented controls, tables, badges, stat tiles, panels, toasts, dialogs, and empty states.
7. THE Design_System SHALL display a visible focus indicator of at least 2 pixels on every interactive element.
8. WHERE the operating system requests reduced motion, THE Design_System SHALL disable non-essential transitions and animations.
9. THE Design_System SHALL never use color as the only indicator of side, profit, loss, status, or provenance, and SHALL pair each such color with text or an icon.

### Requirement 3: Data provenance and truthful presentation

**User Story:** As an operator, I want every number labeled with its source, so that I never confuse synthetic, paper, demo, testnet, and real-market observations.

#### Acceptance Criteria

1. THE Workstation_App SHALL display a Provenance_Label on every panel that shows prices, balances, positions, orders, forecasts, backtest results, or connector status.
2. THE Workstation_App SHALL derive each Provenance_Label from fields returned by the Terminal_Backend (`synthetic`, `source`, `provenance`, connector `mode`, or the documented data scope of the endpoint).
3. IF a Terminal_Backend response lacks a value, THEN THE Workstation_App SHALL display "Unavailable" or an em dash with an explanation, and SHALL NOT substitute a default, sample, or computed placeholder value.
4. THE Application_Shell SHALL display persistent environment badges stating "Paper trading only" and "Live execution disabled".
5. IF the Paper_Engine reports a profit factor while no closed position has a loss, THEN THE Workstation_App SHALL display "No losing trades" instead of the numeric profit factor.
6. IF the Paper_Engine reports no closed positions, THEN THE Workstation_App SHALL display "No closed trades" instead of a win rate.
7. THE Workstation_App SHALL label synthetic research results as "Synthetic · not evidence of real-market performance" wherever strategy, backtest, or forecast metrics are shown.

### Requirement 4: Asynchronous panel states

**User Story:** As an operator, I want clear loading, empty, error, and disconnected feedback, so that I know whether data is missing, failing, or simply not configured.

#### Acceptance Criteria

1. WHEN a panel starts an asynchronous request, THE Workstation_App SHALL show a loading state within the panel and set `aria-busy="true"` on the panel.
2. WHEN a request returns no records, THE Workstation_App SHALL show an empty state with a short explanation and, where an action exists, a button that performs it.
3. IF a request fails, THEN THE Workstation_App SHALL show an error state that states the cause in plain language and offers a Retry button that repeats only the failed read request.
4. IF a Connector or the AI_Gateway reports `connected: false`, THEN THE Workstation_App SHALL show a disconnected state that states the reported reason and links to the Connections page.
5. WHEN a state-changing request succeeds, THE Workstation_App SHALL announce a success message through an `aria-live="polite"` toast that dismisses itself after 4 seconds without moving focus.
6. IF a state-changing request fails, THEN THE Workstation_App SHALL announce the failure through a `role="alert"` message adjacent to the control that started it.
7. WHILE a state-changing request is pending, THE Workstation_App SHALL disable the control that started it.
8. THE Workstation_App SHALL map known Terminal_Backend error codes to plain-language messages and SHALL show the raw error code only as secondary text.

### Requirement 5: Overview

**User Story:** As an operator, I want a single overview of portfolio, market, AI activity, system status, and recent transactions, so that I can assess the workstation at a glance.

#### Acceptance Criteria

1. THE Workstation_App SHALL show on the Overview page the paper equity, cash balance, realized PnL, unrealized PnL, drawdown, and Operating_Mode from `GET /api/trading/summary`, each with the `PAPER` Provenance_Label.
2. THE Workstation_App SHALL show on the Overview page a paper equity chart from the Paper_Engine `equity_curve`.
3. THE Workstation_App SHALL show on the Overview page a market overview of Watchlist quotes with their Provenance_Labels.
4. THE Workstation_App SHALL show on the Overview page the Autonomous_Runner state, the latest runner decision, the AI_Gateway connection state, and the latest orchestrator session state.
5. THE Workstation_App SHALL show on the Overview page system status from `GET /api/v1/health` and `GET /api/v1/security`, including historical admission gate states.
6. THE Workstation_App SHALL show on the Overview page the five most recent paper orders with time, symbol, side, quantity, price, and status.
7. THE Workstation_App SHALL keep the existing Overview research dashboard controls, including the "Run complete research preview" button, the "Completed jobs" stat, and the "Observed market data" panel.

### Requirement 6: Trading workstation charts and watchlist

**User Story:** As a trader, I want interactive candlestick charts and a watchlist, so that I can observe price action before making paper decisions.

#### Acceptance Criteria

1. THE Candle_Service SHALL return closed OHLC bars only, each with UTC start time, open, high, low, close, and the source Provenance_Label.
2. THE Candle_Service SHALL accept only allowlisted combinations of source, symbol, and timeframe, and SHALL reject any other combination with HTTP 400 and error code `unsupported_candle_request`.
3. WHERE the source is the synthetic Strategy Lab fixture, THE Candle_Service SHALL aggregate the integrity-verified fixture with the existing `CandleAggregator` and SHALL label the bars `SYNTHETIC`.
4. WHERE the source is the Binance public market, THE Candle_Service SHALL read at most 200 closed bars through the existing CCXT public read-only adapter and SHALL label the bars `READ-ONLY MARKET`.
5. IF the external market source or its dependency is unavailable, THEN THE Candle_Service SHALL return HTTP 503 with error code `candles_unavailable` and no bars.
6. THE Trading_Workstation SHALL render candles with the verified Lightweight Charts bundle, with crosshair OHLC readout, zoom, pan, and a reset-range control.
7. WHERE the verified chart bundle is not loaded, THE Trading_Workstation SHALL render the most recent bars as an OHLC table and state that interactive charts are unavailable.
8. THE Trading_Workstation SHALL overlay paper fills for the charted symbol as markers labeled BUY or SELL.
9. THE Watchlist SHALL list allowlisted instruments with latest price, bid, ask, observation time in UTC, and Provenance_Label.
10. WHEN the operator selects a Watchlist instrument, THE Trading_Workstation SHALL load its chart and prefill the Order_Ticket symbol.
11. WHERE automatic refresh is enabled, THE Watchlist SHALL refresh quotes at an interval of at least 5 seconds, and SHALL provide a Pause refresh control.
12. THE Terminal_Backend SHALL expose `GET /api/trading/watchlist` returning one entry per allowlisted instrument with the quote fields and Provenance_Label, using a synthetic adapter instance separate from the Autonomous_Runner feed for synthetic instruments and the existing CCXT public read-only adapter for market instruments.
13. IF a Watchlist instrument quote cannot be read, THEN THE Terminal_Backend SHALL return that entry with status `unavailable`, an error code, and no price fields.

### Requirement 7: Order ticket and operating modes

**User Story:** As a trader, I want a clear order ticket and mode selector, so that I can trade on paper manually, with approval, or autonomously.

#### Acceptance Criteria

1. THE Trading_Workstation SHALL provide an Operating_Mode segmented control with Manual, Semi-auto, and Autonomous options and a one-line description of each mode's execution behavior.
2. WHEN the operator selects an Operating_Mode, THE Trading_Workstation SHALL call `POST /api/trading/mode` and display the mode returned by the Paper_Engine.
3. THE Order_Ticket SHALL provide labeled inputs for symbol, price, and quantity, and BUY, SELL, and HOLD actions.
4. WHEN the Order_Ticket is submitted, THE Trading_Workstation SHALL send the values to `POST /api/trading/signal` and display the returned result status and reason.
5. IF price or quantity is not a finite positive decimal, THEN THE Order_Ticket SHALL show an inline error below the field and SHALL NOT send the request.
6. WHILE the Operating_Mode is `manual`, THE Order_Ticket SHALL state that submissions are recorded as signals without a paper fill.
7. WHILE the Operating_Mode is `semi-auto`, THE Order_Ticket SHALL state that submissions create intents that need approval.
8. WHILE the Emergency_Stop is active, THE Order_Ticket SHALL disable BUY and SELL and state that Emergency Stop must be cleared first.
9. THE Order_Ticket SHALL state that short selling is disabled and that SELL reduces or closes an existing long position.
10. WHEN the operator selects a Watchlist quote price, THE Order_Ticket SHALL prefill the price field with that quote and show its Provenance_Label.

### Requirement 8: Positions and order management

**User Story:** As a trader, I want to manage open positions and pending intents, so that I control exposure without leaving the workstation.

#### Acceptance Criteria

1. THE Trading_Workstation SHALL list open positions with symbol, side, quantity, entry price, current price, unrealized PnL, stop loss, take profit, strategy, and open time.
2. WHEN the operator activates Close for a position, THE Trading_Workstation SHALL ask for confirmation in a dialog and, on confirmation, call `POST /api/trading/positions/{position_id}/close`.
3. THE Trading_Workstation SHALL list orders with time, symbol, side, quantity, price, fee, strategy, status, and reason.
4. WHEN the operator activates Approve for a `PENDING_APPROVAL` order, THE Trading_Workstation SHALL call `POST /api/trading/approve` with the order identifier and refresh positions and orders.
5. WHEN a position, order, approval, or close request completes, THE Trading_Workstation SHALL refresh account summary, positions, orders, and chart fill markers from the Terminal_Backend.
6. THE Trading_Workstation SHALL provide a "Reset paper account" action that asks for confirmation and a starting balance, and calls `POST /api/trading/reset`.
7. IF `POST /api/trading/reset` returns `runner_busy`, THEN THE Trading_Workstation SHALL state that the Autonomous_Runner must be stopped first.

### Requirement 9: Autonomous runner controls

**User Story:** As a trader, I want to start, pause, resume, step, and stop the autonomous paper runner, so that I can supervise autonomous paper trading.

#### Acceptance Criteria

1. THE Trading_Workstation SHALL show the Autonomous_Runner state, symbol, strategy, quantity, interval, ticks processed, and last error from `GET /api/trading/autonomous/status`.
2. THE Trading_Workstation SHALL provide Start Runner, Pause, Resume, Deterministic Step, and Stop Runner controls that call the corresponding `/api/trading/autonomous/*` endpoints.
3. THE Trading_Workstation SHALL enable only the runner controls valid for the current runner state.
4. THE Trading_Workstation SHALL provide a decision source selector with Deterministic S2 and AI proposal options, and SHALL disable the AI proposal option with the reason when `GET /api/trading/ai-status` reports `attempt_available: false`.
5. THE Trading_Workstation SHALL show the runner decision history with time, symbol, price, source, decision, reason, decision source, and execution status.
6. WHILE the Autonomous_Runner state is `running`, THE Trading_Workstation SHALL refresh runner status, summary, and history at an interval of at least 2 seconds.
7. THE Trading_Workstation SHALL label the runner feed as `SYNTHETIC` and state that forward paper trading on external feeds is not admitted.

### Requirement 10: Emergency Stop

**User Story:** As an operator, I want a global, unmistakable Emergency Stop, so that I can halt all paper activity from any page.

#### Acceptance Criteria

1. THE Application_Shell SHALL show an Emergency Stop button in the top bar on every authenticated page.
2. WHEN the operator activates Emergency Stop, THE Application_Shell SHALL ask for confirmation in a dialog whose default focus is the Cancel button.
3. WHEN the operator confirms Emergency Stop, THE Application_Shell SHALL call `POST /api/trading/emergency-stop` and display the resulting Paper_Engine state.
4. WHILE the Paper_Engine reports `emergency_stopped: true`, THE Application_Shell SHALL display an "Emergency stop active" status banner with a Clear Emergency Stop action.
5. WHEN the operator confirms Clear Emergency Stop, THE Application_Shell SHALL call `POST /api/trading/emergency-stop/clear` and refresh the Paper_Engine state.
6. THE Application_Shell SHALL style Emergency Stop with the danger color, the label "Emergency Stop", and spatial separation from navigation links.

### Requirement 11: Risk controls

**User Story:** As a risk-conscious operator, I want to view and tighten paper risk limits, so that I can enforce stricter discipline without loosening shipped safeguards.

#### Acceptance Criteria

1. THE Terminal_Backend SHALL expose `GET /api/trading/risk` returning current Risk_Limits, their Risk_Ceilings, fee and slippage basis points, and whether short selling is allowed.
2. THE Terminal_Backend SHALL expose `POST /api/trading/risk` that accepts Risk_Limit values as decimal strings.
3. IF a submitted Risk_Limit is not a finite decimal greater than zero and less than or equal to its Risk_Ceiling, THEN THE Terminal_Backend SHALL reject the request with HTTP 400 and error code `risk_limit_out_of_bounds` and SHALL leave all Risk_Limits unchanged.
4. WHEN `POST /api/trading/risk` succeeds, THE Terminal_Backend SHALL apply the values to the mounted Paper_Engine and Autonomous_Runner configurations and persist them in the workspace trading settings file.
5. WHEN the Terminal_Backend starts with persisted Risk_Limits, THE Terminal_Backend SHALL apply each persisted value that is within its Risk_Ceiling and SHALL use the Risk_Ceiling for any value that is missing or out of bounds.
6. THE Settings page SHALL display Risk_Limits as editable fields with their Risk_Ceilings and SHALL state that limits can only be tightened.
7. THE Workstation_App SHALL display short selling as disabled and SHALL NOT offer a control to enable it.

### Requirement 12: Intelligence

**User Story:** As a researcher, I want the AI Council, forecasting, autonomous research, provider usage, research memory, and decision history in one Intelligence area, so that I can supervise AI activity.

#### Acceptance Criteria

1. THE Workstation_App SHALL list the AI Research Council, Forecasting Lab, Research Orchestrator, Macro Intelligence, Economic Calendar & Event Research, and Intelligence Hub pages under the Intelligence navigation section.
2. THE Intelligence Hub page SHALL show the seven Council roles with their latest opinion mode and summary from verified Council evidence, or an empty state that links to the AI Research Council page.
3. THE Terminal_Backend SHALL expose `GET /api/v1/providers/usage` returning, from the Usage_Ledger opened read-only, per-provider request counts, reserved tokens, charged tokens, reasoning tokens, and charged nano-USD.
4. IF the Usage_Ledger does not exist, THEN `GET /api/v1/providers/usage` SHALL return an empty usage list with status `empty`.
5. THE Intelligence Hub page SHALL show token consumption from `GET /api/v1/providers/usage` and the configured token and spend limits from `GET /api/v1/providers`.
6. THE Intelligence Hub page SHALL show research memory episodes and verified experiment records from completed orchestrator sessions and `GET /api/v1/evidence/experiments`.
7. THE Intelligence Hub page SHALL show a decision history combining Autonomous_Runner decisions, the latest AI trading step, and orchestrator proposals, each with time, source, decision, and validation or execution status.
8. THE Intelligence Hub page SHALL show the latest matched forecast comparison from `GET /api/v1/forecasts/aligned-comparison` with model, status, MAE, and coverage.
9. THE Workstation_App SHALL label external AI results with the returned model and execution mode, and SHALL label deterministic or mock results as deterministic or mock.

### Requirement 13: Portfolio and history

**User Story:** As a trader, I want balances, positions, orders, a journal, performance, and execution history in one place, so that I can review paper trading outcomes.

#### Acceptance Criteria

1. THE Portfolio & History page SHALL show starting balance, cash balance, equity, realized PnL, unrealized PnL, and drawdown from the Paper_Engine summary with the `PAPER` Provenance_Label.
2. THE Portfolio & History page SHALL show equity and drawdown charts from the Paper_Engine `equity_curve`.
3. THE Portfolio & History page SHALL show performance metrics computed from closed positions: closed trade count, win count, loss count, win rate, gross profit, gross loss, profit factor, and average realized PnL per trade.
4. THE Portfolio & History page SHALL show a trading journal of orders and runner decisions sorted by time descending, with filters for symbol, side, status, and source.
5. THE Portfolio & History page SHALL show an execution history of `FILLED` orders with fill price, fee, and notional.
6. THE Portfolio & History page SHALL show closed positions with entry, exit, quantity, realized PnL, open time, and close time.
7. THE Portfolio & History page SHALL provide a CSV export of the journal that uses the displayed rows and values exactly.
8. THE Portfolio & History page SHALL show external Connector account summaries only when the Connector reports `connected: true`, labeled with the Connector mode.

### Requirement 14: Strategy and backtesting

**User Story:** As a researcher, I want strategy configuration, benchmark comparison, equity curves, drawdown, and backtest results grouped together, so that I can compare strategies consistently.

#### Acceptance Criteria

1. THE Workstation_App SHALL list Strategy Research Lab, Backtesting Terminal, Research Workspace, and Experiment History under the Strategy & Backtesting navigation section.
2. THE Strategy Research Lab and Backtesting Terminal pages SHALL keep their existing controls, verified result tables, equity charts, drawdown charts, and benchmark rankings.
3. THE Strategy Research Lab and Backtesting Terminal pages SHALL render results with Design_System tables, charts, stat tiles, and Provenance_Labels.
4. THE Backtesting Terminal page SHALL show a benchmark comparison table of strategy net PnL, drawdown, and closed trades for each verified simulation.

### Requirement 15: AI Gateway connection

**User Story:** As an operator, I want to configure the AI Gateway and 9Router securely, so that AI features work without exposing credentials or incurring unauthorized cost.

#### Acceptance Criteria

1. THE Connections page SHALL provide an AI Gateway section that uses the existing `/api/v1/providers/test` and `/api/v1/providers/connect` endpoints with base URL, API key, billing tier, and advanced budget fields.
2. THE Connections page SHALL render the API key field as a password input with `autocomplete="off"`, a show or hide toggle, and helper text stating that the key is held in session memory only.
3. WHEN the AI Gateway connection succeeds, THE Connections page SHALL clear the API key field and show the resolved route, tier, and credential readiness.
4. IF the operator selects the paid tier while the Terminal_Backend reports `paid_authorized: false`, THEN THE Connections page SHALL disable Save & Connect and state that paid inference requires launch-time authorization.
5. THE Connections page SHALL show 9Router as the default local gateway preset with base URL `http://127.0.0.1:20128/v1`.
6. THE Workstation_App SHALL never display, log, or store a Session_Secret value in the Preference_Store, the DOM after submission, or the URL.

### Requirement 16: Broker, exchange, and wallet connections

**User Story:** As an operator, I want to configure MT5, crypto exchanges, and Solana with clear status and diagnostics, so that I know exactly which connections are usable and in which mode.

#### Acceptance Criteria

1. THE Connections page SHALL show each Connector with name, mode, connected state, status text, capabilities, last checked time in UTC, and error detail from `GET /api/trading/connectors`.
2. THE Connections page SHALL provide configuration forms for MT5 demo login and server and password, CCXT exchange and testnet flag and API key and secret, and Solana RPC URL and public wallet address, saved through `POST /api/trading/settings`.
3. WHEN the operator saves Connector settings, THE Connections page SHALL send `***` for each secret field the operator left unchanged so that existing Session_Secrets, including the AI_Gateway key, are preserved.
4. THE Connections page SHALL show for each secret field whether a Session_Secret is held, using the `has_*` flags from `GET /api/trading/settings`, and SHALL never prefill secret values.
5. THE Connections page SHALL provide a "Disconnect all credentials" action that asks for confirmation and calls `POST /api/trading/credentials/disconnect`.
6. THE Connections page SHALL provide a Test action per Connector that re-reads `GET /api/trading/connectors` and shows the refreshed status.
7. THE Connections page SHALL show read-only market diagnostics for the Binance public ticker, the Binance closed one-minute bar, and the MT5 demo quote, each with the result or the reported unavailability.
8. THE Connections page SHALL state that live execution is disabled for every Connector, that MT5 requires a verified demo account, and that Solana monitoring never accepts private keys or seed phrases.

### Requirement 17: Settings and preferences

**User Story:** As an operator, I want to set display preferences and review system diagnostics, so that the workstation fits my workflow.

#### Acceptance Criteria

1. THE Settings page SHALL provide preferences for display time zone (UTC, Asia/Jakarta, or browser local), table density (comfortable or compact), and automatic market refresh (on or off).
2. WHEN the operator changes a preference, THE Workstation_App SHALL store it in the Preference_Store and apply it without a page reload.
3. WHEN the Workstation_App loads, THE Workstation_App SHALL apply stored preferences and use defaults UTC, comfortable, and on for missing or invalid entries.
4. THE Settings page SHALL include the Risk_Limits editor defined in Requirement 11.
5. THE Settings page SHALL show system diagnostics from `GET /api/v1/health` and links to the Security & Admission page.
6. THE Workstation_App SHALL store only non-sensitive display preferences in the Preference_Store.

### Requirement 18: Responsive layout and accessibility

**User Story:** As an operator using a desktop or a phone, I want the workstation to stay readable and operable, so that I can monitor and act from any screen.

#### Acceptance Criteria

1. THE Workstation_App SHALL lay out pages without horizontal document scrolling at viewport widths of 390, 768, 1280, and 1920 CSS pixels.
2. WHILE the viewport width is at least 1280 CSS pixels, THE Trading_Workstation SHALL show the Watchlist, chart, and Order_Ticket side by side.
3. WHILE the viewport width is less than 1024 CSS pixels, THE Trading_Workstation SHALL stack the chart, Order_Ticket, Watchlist, positions, and orders in that order.
4. THE Workstation_App SHALL keep wide tables inside horizontally scrollable regions that have an accessible name and keyboard focus.
5. THE Workstation_App SHALL provide interactive targets of at least 24 by 24 CSS pixels on desktop and at least 44 by 44 CSS pixels at viewport widths of 760 CSS pixels or less.
6. THE Workstation_App SHALL give every form control a visible label and connect helper and error text with `aria-describedby`.
7. THE Workstation_App SHALL trap focus inside open dialogs, close dialogs on Escape, and return focus to the triggering control when a dialog closes.
8. THE Workstation_App SHALL provide each chart with an accessible name and a text summary of its latest value.

### Requirement 19: Security and safety preservation

**User Story:** As the owner, I want the new application to keep every existing security and safety control, so that the redesign cannot introduce real-money risk or data exposure.

#### Acceptance Criteria

1. THE Terminal_Backend SHALL keep the existing loopback host check, origin check, `X-AQ-Local` POST guard, 4096-byte POST body limit, session cookie authentication, and Content-Security-Policy unchanged.
2. THE Workstation_App SHALL load only same-origin scripts, styles, and images, and SHALL use no inline scripts and no inline event handler attributes.
3. THE Workstation_App SHALL send every state-changing request with `Content-Type: application/json` and `X-AQ-Local: 1`.
4. THE Workstation_App SHALL render all Terminal_Backend values through text nodes or attribute setters and SHALL NOT assign backend values to `innerHTML`.
5. THE Terminal_Backend SHALL NOT add any route that places orders with a real-money broker, signs blockchain transactions, or enables live execution.
6. THE new Terminal_Backend endpoints SHALL open existing SQLite databases read-only, except `POST /api/trading/risk`, which writes only the workspace trading settings file.
7. THE Terminal_Backend SHALL NOT change historical admission gate evaluation, paid-usage authorization, or the AI request budget enforcement.

### Requirement 20: Compatibility and verification

**User Story:** As the owner, I want proof that the application works and that nothing regressed, so that I can review the draft pull request with confidence.

#### Acceptance Criteria

1. THE Regression_Suite SHALL pass on Windows with Microsoft Edge, with the same or a larger number of passing tests than the `0286112` baseline and zero failures.
2. THE Regression_Suite SHALL include unit tests for `GET /api/trading/risk`, `POST /api/trading/risk`, the Candle_Service, the Watchlist quote endpoint, and `GET /api/v1/providers/usage`.
3. THE Regression_Suite SHALL include Edge and Chromium browser tests that cover grouped navigation, the Trading_Workstation manual, semi-auto approval, close, runner, and Emergency Stop workflow, restart persistence, Connections settings preservation, the Settings preference and risk workflow, and 390-pixel layout without horizontal scrolling.
4. WHEN an existing browser test depends on the removed Trading Workstation navigation button, THE Regression_Suite SHALL replace that dependency with the Trading Workstation navigation link and keep every behavioral assertion.
5. THE delivery SHALL include desktop and mobile screenshots of Overview, Trading Workstation, Intelligence Hub, Portfolio & History, Strategy Research Lab, Backtesting Terminal, Connections, and Settings captured from the running Workstation_App in Microsoft Edge.
6. THE delivery SHALL include a dedicated branch and a draft pull request whose history contains commit `0286112`, plus hosted GitHub CI results for the final commit.
7. THE delivery SHALL include an implementation report in Indonesian that lists verified results and remaining limitations.
