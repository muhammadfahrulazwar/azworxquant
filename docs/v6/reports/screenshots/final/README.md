# Workstation_App screenshots

Desktop and mobile captures of the eight major pages (Requirement 20.5), produced by
`tools/capture_application_screenshots.py` from the running local terminal.

- Captured: 2026-12-10 06:54 UTC
- Application source: `47b420a` on branch `codex/application-completion`
- Browser: Microsoft Edge 158.0.4370.61 (Playwright 1.65.3), reduced motion, device scale factor 1
- Chart bundle: served (`lightweight-charts.standalone.production.js`, SHA-256 `338a625ece52c5b85fb026e222dad5d0f365f745060afbfae96bda91636142e9`)
- Viewports: desktop 1280×900, mobile 390×844; every PNG is a full-page capture
- Terminal: loopback `127.0.0.1`, temporary workspace, no provider configuration, no `--allow-external`, no `--allow-paid`, no credential entered

## Data shown

All values are synthetic or paper. None of them is evidence of real-market performance.

- Research (SYNTHETIC): one Backtesting Terminal job (S1, reference engine, XAU/USD synthetic fixture),
  one offline AI Research Council job, one default Strategy Research Lab synthetic batch, and one
  Overview "Run complete research preview" deterministic offline orchestrator cycle.
- Paper trading (PAPER): semi-auto XAU/USD intents BUY 0.5 at 2645.00, SELL 0.5 at 2655.00 and
  BUY 0.5 at 2650.00, each approved; then 10 deterministic autonomous runner steps on the synthetic feed (decisions: BUY 5, HOLD 4, SELL 1); then one semi-auto
  BUY 0.25 intent left pending approval. Intent prices are synthetic fixture levels; paper fills
  include the configured fee and slippage.
- Trading Workstation shows the Paper fills series, built from filled orders of the selected
  instrument using execution prices and execution-time UTC buckets.
- Paper account at capture: equity 9985.42 USD, cash 9994.25 USD, mode semi-auto.
- Watchlist BTC/USDT: read by the app's own public read-only market path; it shows
  "Unavailable" in these captures.

## Files

| File | Page | Width | Size (bytes) | Pixels |
| --- | --- | --- | ---: | --- |
| `overview-desktop.png` | Overview | desktop 1280px | 389217 | 1280×5355 |
| `trading-workstation-desktop.png` | Trading Workstation | desktop 1280px | 395611 | 1280×3439 |
| `intelligence-hub-desktop.png` | Intelligence Hub | desktop 1280px | 246150 | 1280×2364 |
| `portfolio-history-desktop.png` | Portfolio & History | desktop 1280px | 343662 | 1280×3514 |
| `strategy-research-lab-desktop.png` | Strategy Research Lab | desktop 1280px | 454900 | 1280×6425 |
| `backtesting-terminal-desktop.png` | Backtesting Terminal | desktop 1280px | 145728 | 1280×1428 |
| `connections-desktop.png` | Connections | desktop 1280px | 296138 | 1280×3193 |
| `settings-desktop.png` | Settings | desktop 1280px | 156330 | 1280×1707 |
| `overview-mobile.png` | Overview | mobile 390px | 312197 | 390×7112 |
| `trading-workstation-mobile.png` | Trading Workstation | mobile 390px | 260559 | 390×4809 |
| `intelligence-hub-mobile.png` | Intelligence Hub | mobile 390px | 136593 | 390×2743 |
| `portfolio-history-mobile.png` | Portfolio & History | mobile 390px | 231284 | 390×4625 |
| `strategy-research-lab-mobile.png` | Strategy Research Lab | mobile 390px | 302885 | 390×7241 |
| `backtesting-terminal-mobile.png` | Backtesting Terminal | mobile 390px | 88244 | 390×2024 |
| `connections-mobile.png` | Connections | mobile 390px | 244712 | 390×5424 |
| `settings-mobile.png` | Settings | mobile 390px | 114057 | 390×2640 |
