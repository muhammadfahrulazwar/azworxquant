# Architecture v5.0

Modular monolith, small process count, explicit ownership. Initial code in `azworxquant/` (one package); extract internal submodules as needed, not empty placeholder services. Python for contracts/orchestration; NautilusTrader adapter target (stable release spike); Polars for features; DuckDB reads Parquet; SQLite stores paper transactions; FastAPI and React/TypeScript + Lightweight Charts later. No imports from strategy or agents into execution internals.

```text
PUBLIC ARCHIVE GET -> raw envelope -> normalize -> quality -> immutable Parquet
                                            |                |
                                            +-> replay/feature lab <- DuckDB
                                                  |
                                            approved strategy -> Signal
                                                  |
                                                Intent
                                                  |
                                          deterministic RiskDecision
                                                  |
                                           approved paper-only executor
                                                  |
                                          report -> reconcile -> SQLite
                                                  |
                                           read API -> operator UI
Research sandbox -> hypothesis -> isolated tests -> owner approval -> version registry
```

Contracts planned: RawEnvelope(source, received_at, payload_hash), MarketBar(v1, stream key, UTC interval, OHLCV, received_at), FeatureSnapshot(as_of, inputs_hash), Signal(strategy_version, valid_until, target), OrderIntent(id, signal_id, quantity, policy_version), RiskDecision(intent_id, approval, reasons, cap), ExecutionReport(simulated fill_id, fee, slippage, timestamps), PortfolioSnapshot, ResearchSignal (never executable). MarketBar and replay are implemented; others are specifications.

Content identity is separate from ingest receipt. Semantic bar key = source/symbol/timeframe/open_time. Content hash excludes received_at; full replay hash includes first observed receipt. Conflicting revisions halt instead of overwrite; later raw store preserves both and records approved revision policy. Synthetic source cannot be used as evidence of venue behavior.

Backtest adapter must consume the same approved strategy inputs and generate replayable traces. Compare with small independent reference accounting implementation; never adopt unverified v2 pre-release APIs. Ledger single writer/atomic transactions; durable state and audit journal survive restart; local file hashes/backup checks before rearm. API local bind by default; authorization required before remote access; dashboard no credential access. Research-plane filesystem/network isolation remains pending, not claimed enforced.


02E owner amendment (2026-12-07): Binance Vision BTC/USDT spot hourly is the selected historical research candidate; no IDR conversion or equivalence. Indodax inactive; live WebSocket, CCXT, NautilusTrader formally deferred and not G02 prerequisites. G02-A requires engineering, regression and security evidence; G02-B requires permitted real data, verified semantics, manifests and replay. Neither gate is approved merely by this amendment. See ADR 0005 and 02E report. No live execution, paid service, private credentials or Phase 03.
