# Implementation backlog

| Task | Status | Acceptance / dependency |
|---|---|---|
| AQ-101 | DONE local | reconcile v4 master PRD vs research, produce v5 without overwriting original |
| AQ-102 | DONE local | ADR scope, architecture, risk and threat model |
| AQ-103 | DONE local | research inventory with evidence and unknowns |
| AQ-104 | DONE local | runnable offline package, strict paper config |
| AQ-105 | DONE local | MarketBar contract, synthetic fixture and deterministic replay |
| AQ-106 | DONE local | 20 local tests, CI definition, evidence outputs |
| AQ-107 | OPEN | owner hardware/OS, remote repository history and publishing/license decision |
| AQ-108 | OPEN | resolve CI actions and run actual remote matrix; review dependency gates |
| AQ-201 | NEXT | verify source data terms and probe official GET endpoints; document endpoint-specific semantics |
| AQ-202 | TODO | capture raw fixtures, exact Decimal adapter, typed provider error handling |
| AQ-203 | TODO | version/pin audited dependencies; Parquet append-only store and DuckDB manifest queries |
| AQ-204 | TODO | requested-range validation, gap/backfill/reconnect, duplicate/collision quarantine |
| AQ-205 | TODO | immutable dataset manifest and deterministic replay on verified data |
| AQ-206 | TODO | CCXT independent cross-check and stable NautilusTrader compatibility spike |
| AQ-301 | G02 | reference backtest, B0/B1/S1, locked experiment protocol |
| AQ-401 | G03 | deterministic risk policy and safety tests |
| AQ-501 | G04 | paper simulator, atomic ledger, reconciliation and kill switch |
| AQ-601 | G05 | FastAPI + React UI with health/audit |
| AQ-701 | G06 | forward paper soak and recovery |
| AQ-801+ | G07 | model/agent/learning experiments after evidence gates |

G01 local baseline only: no remote or dependency adoption pass. AQ-201 may proceed as local research after rights check; no access to private venue or actual funds.
