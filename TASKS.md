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
| AQ-108 | DONE (restricted scope) | CI, pinned wheel/security evidence and limited DuckDB adoption approved; no production approval |
| AQ-201 | BLOCKED | Binance Vision selected; owner terms acceptance, eligible environment and actual semantics unverified |
| AQ-202 | IMPLEMENTED / REVIEW | raw receipts, Decimal adapter, fixture tests; real semantics blocked |
| AQ-203 | PASS (engineering scope) | fixture Parquet/DuckDB verified and limited adoption approved; actual dataset pending G02-B |
| AQ-204 | PASS (historical fixture scope) | resume, abrupt process termination and concurrency verified; live stream deferred |
| AQ-205 | PARTIAL | manifest and deterministic raw replay fixture path; real-data evidence blocked |
| AQ-206 | DEFERRED | CCXT/NautilusTrader and live stream not required for historical research |
| AQ-301 | G02 | reference backtest, B0/B1/S1, locked experiment protocol |
| AQ-401 | G03 | deterministic risk policy and safety tests |
| AQ-501 | G04 | paper simulator, atomic ledger, reconciliation and kill switch |
| AQ-601 | G05 | FastAPI + React UI with health/audit |
| AQ-701 | G06 | forward paper soak and recovery |
| AQ-801+ | G07 | model/agent/learning experiments after evidence gates |

G01 remote foundation CI verified. G02 not approved; use Phase 02B report for exact test evidence. No Phase 03 or production adoption.

02C: AQ-108/AQ-203 candidate CI repair and hash pins; AQ-201 staged discovery remains blocked by permission; AQ-204 checkpoint-based stream recovery strengthened; AQ-205 real admission blocked; AQ-206 actual integrations pending. See 02C report for observed results.


02E owner amendment (2026-12-07): Binance Vision BTC/USDT spot hourly is the selected historical research candidate; no IDR conversion or equivalence. Indodax inactive; live WebSocket, CCXT, NautilusTrader formally deferred and not G02 prerequisites. G02-A requires engineering, regression and security evidence; G02-B requires permitted real data, verified semantics, manifests and replay. Neither gate is approved merely by this amendment. See ADR 0005 and 02E report. No live execution, paid service, private credentials or Phase 03.


02F (2026-12-07): historical monthly resume journal, fixture archive-to-Parquet/restart tests, OSV package scan and CycloneDX candidate inventory added. OSV job 146506497703 returned zero findings for DuckDB 1.4.4 and websockets 16.0; PyPI digest matches verified for Linux CPython 3.13 wheels. No native binary or attestation clearance. Real acquisition remains gated on owner terms/eligibility and independent security approval; do not use hosted runners to circumvent restrictions. No Phase 03. See 02F report for exact evidence.


02G (2026-12-07): security review fixes verified at aa80350222052fa59835bcd6bb2eb205d1680de1, CI 47784450332: 8/8 regression matrix and security job success; all nine pinned wheel digests, license metadata and publisher attestations verified, OSV zero findings for two packages. Proposed narrowly scoped adoption remains pending independent management approval. Owner terms/access eligibility not confirmed; no real acquisition. G02-A technical evidence complete for limited scope, approval pending; G02-B blocked. See 02G report.

02H management decision (2026-12-07): G02-A PASS for restricted historical research only. ADR 0006 APPROVED by the management decision supplied in Mission 02H: exact verified DuckDB 1.4.4 artifacts, isolated private noncommercial paper-only research, local private storage, extension autoload/autoinstall disabled, no secrets. Websockets 16.0 remains legacy fixture-only. Residual native-binary and supply-chain risks remain; no formal certification or production approval. G02-B BLOCKED: no genuine owner terms acceptance or eligible execution environment confirmed, zero real candles; acquisition not attempted. Owner authorization is separate. G02 remains blocked, no merge or Phase 03. See 02H report. This decision supersedes earlier pending-adoption status, without rewriting historical reports.
