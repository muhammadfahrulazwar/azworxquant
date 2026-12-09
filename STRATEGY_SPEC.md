# Strategy lab specification

## V5 design notes

B0 cash/no exposure; B1 buy-and-hold with same initial cash, cost and eligibility rules; S1 low-parameter long/flat trend-following; S2 breakout only after S1 pipeline passes. Candidate S1 reference: fast/slow SMA (24/72 hourly closes) as a testable initial hypothesis, no chosen optimal parameters; pre-register before data inspection and freeze holdout. No use of future bar high/low/close for fill at the same decision time. Signal on complete known bar; fill only at subsequent eligible event with modeled costs, no same-close assumption. A next-open simulation is a proxy and must be labeled; no fake fill during missing data. Compare candidate with constant exposure/cash as relevant.

Chronological splits, expanding or rolling walk-forward, untouched final holdout; freeze model/features/costs/metrics first. Record all trials, not just winners; purge/embargo overlapping labels. Fit transforms only on training. Pre-register data ranges, minimum evidence, cost scenarios 1x/2x/3x and delay sensitivities before final holdout. Exact fee/quantity/tick/min-notional from verified venue schedule; unknown inputs block economic conclusion.

Metrics: net total return, drawdown, turnover, exposure, count, average trade, volatility, Sharpe/Sortino with declared sampling/risk-free assumptions, regime slices, DSR where applicable. B0 Sharpe may be undefined; report NA rather than fabricated zero. Report FAIL/PASS/INCONCLUSIVE independently from engineering test result. No optimization of thresholds to reach promised return.

## V6.1 synthetic XAU/USD research

Mission 20 runs S0 cash, existing S1 EMA, S2 BOS/CHoCH and S3 closed-bar mean reversion on matched reference execution scenarios. S3 accepts a 3/5/8-bar mean and a 12/20/30-cent dip. Rolling features reset across gaps. S3 exits on recovery to the rolling mean or the shared stop, time or risk controls. Methods, bounded grid, validation split and measured results are in the [Mission 20 specification and runbook](docs/v6/ADR-0005-bounded-strategy-research.md).
