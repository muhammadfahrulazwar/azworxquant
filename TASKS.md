# Implementation backlog

| Task | Status | Acceptance / dependency |
|---|---|---|
| AQ-101 | DONE local | reconcile v4 master PRD vs research, produce v5 without overwriting original |
| AQ-102 | DONE local | ADR scope, architecture, risk and threat model |
| AQ-103 | DONE local | research inventory with evidence and unknowns |
| AQ-104 | DONE local | runnable offline package, strict paper config |
| AQ-105 | DONE local | MarketBar contract, synthetic fixture and deterministic replay |
| AQ-106 | DONE local | 20 local tests, CI definition, evidence outputs |
| AQ-107 | PARTIAL | private repo/history verified; owner hardware/OS and project license unknown |
| AQ-108 | PARTIAL | Phase 01 remote matrix 8/8 verified; dependency adoption remains open |
| AQ-201 | BLOCKED | official docs reviewed; written data archival permission and real semantics unverified |
| AQ-202 | IMPLEMENTED / REVIEW | raw receipts, Decimal adapter, fixture tests; real semantics blocked |
| AQ-203 | PARTIAL | candidate-pinned fixture Parquet/DuckDB implementation; adoption gate open |
| AQ-204 | PARTIAL | fixture backfill/stream/checkpoint; live reconnect unverified |
| AQ-205 | PARTIAL | manifest and deterministic raw replay fixture path; real-data evidence blocked |
| AQ-206 | PARTIAL | comparison helper and metadata assessment; live cross-check/import spike blocked |
| AQ-301 | G02 | reference backtest, B0/B1/S1, locked experiment protocol |
| AQ-401 | G03 | deterministic risk policy and safety tests |
| AQ-501 | G04 | paper simulator, atomic ledger, reconciliation and kill switch |
| AQ-601 | G05 | FastAPI + React UI with health/audit |
| AQ-701 | G06 | forward paper soak and recovery |
| AQ-801+ | G07 | model/agent/learning experiments after evidence gates |

G01 remote foundation CI verified. G02 not approved; use Phase 02B report for exact test evidence. No Phase 03 or production adoption.

02C: AQ-108/AQ-203 candidate CI repair and hash pins; AQ-201 staged discovery remains blocked by permission; AQ-204 checkpoint-based stream recovery strengthened; AQ-205 real admission blocked; AQ-206 actual integrations pending. See 02C report for observed results.


02E owner amendment (2026-12-07): Binance Vision BTC/USDT spot hourly is the selected historical research candidate; no IDR conversion or equivalence. Indodax inactive; live WebSocket, CCXT, NautilusTrader formally deferred and not G02 prerequisites. G02-A requires engineering, regression and security evidence; G02-B requires permitted real data, verified semantics, manifests and replay. Neither gate is approved merely by this amendment. See ADR 0005 and 02E report. No live execution, paid service, private credentials or Phase 03.
