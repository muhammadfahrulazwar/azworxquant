# Master development plan v1.1

Phases retain the 7 December approved roadmap. Each gate is evidence-based, not a calendar promise. A later phase cannot silently bypass a prior safety gate.

| Phase | Scope | Required evidence / gate | Status |
|---|---|---|---|
| 00 | Discovery | desk research, candidate rationale | desk review done; adoption audits pending |
| 01 | Foundation | PRD, ADR, research register, runnable offline scaffold, tests, local commit; repository reconciliation | baseline published privately; remote CI verified; hardware/license/adoption pending |
| 02 | Market data | public endpoint probe, source terms, timestamp/volume verification, raw snapshots, Parquet/DuckDB, replay/gap test | G02-A PASS (restricted management approval); G02-B BLOCKED (owner authorization and real dataset) |
| 03 | Strategy lab | B0/B1/S1, cost and split manifest, deterministic backtest and independent parity | not started |
| 04 | Risk | policy version, decision matrix, property tests, fail-closed state | not started |
| 05 | Paper bot | simulated fill, durable ledger, reconciliation, crash/idempotency and kill switch | not started |
| 06 | Dashboard | React/TS and read/control API, provenance labels, accessibility | not started |
| 07 | Paper soak | forward operations and recovery evidence; locked protocol | not started |
| 08 | Model lab | Kronos/Chronos/Qlib comparison against baseline, model license | not started |
| 09 | Agent lab | isolated roles, no execution, prompt-injection and cost controls | not started |
| 10 | Learning | approved memory/candidate registry, independent promotion and rollback | not started |
| 11 | Expansion/live feasibility | separate authorization, current regulator/venue review | locked |

Phase 01 has no external runtime dependencies. Phase 02 uses Binance Vision historical archives under noncommercial terms; Indodax inactive, then pins a tested Python dependency set. Offline tests must stay runnable. Hardware and target OS are unknown; no purchase decision. Private GitHub publication and baseline CI verified. Owner device compatibility and external dependency adoption remain unresolved.

02C: repair CI and strengthen recovery before G02 independent audit; no change to venue or later phases.


02E owner amendment (2026-12-07): Binance Vision BTC/USDT spot hourly is the selected historical research candidate; no IDR conversion or equivalence. Indodax inactive; live WebSocket, CCXT, NautilusTrader formally deferred and not G02 prerequisites. G02-A requires engineering, regression and security evidence; G02-B requires permitted real data, verified semantics, manifests and replay. Neither gate is approved merely by this amendment. See ADR 0005 and 02E report. No live execution, paid service, private credentials or Phase 03.


02F (2026-12-07): historical monthly resume journal, fixture archive-to-Parquet/restart tests, OSV package scan and CycloneDX candidate inventory added. OSV job 146506497703 returned zero findings for DuckDB 1.4.4 and websockets 16.0; PyPI digest matches verified for Linux CPython 3.13 wheels. No native binary or attestation clearance. Real acquisition remains gated on owner terms/eligibility and independent security approval; do not use hosted runners to circumvent restrictions. No Phase 03. See 02F report for exact evidence.

02H management decision (2026-12-07): G02-A PASS for restricted historical research only. ADR 0006 APPROVED by the management decision supplied in Mission 02H: exact verified DuckDB 1.4.4 artifacts, isolated private noncommercial paper-only research, local private storage, extension autoload/autoinstall disabled, no secrets. Websockets 16.0 remains legacy fixture-only. Residual native-binary and supply-chain risks remain; no formal certification or production approval. G02-B BLOCKED: no genuine owner terms acceptance or eligible execution environment confirmed, zero real candles; acquisition not attempted. Owner authorization is separate. G02 remains blocked, no merge or Phase 03. See 02H report. This decision supersedes earlier pending-adoption status, without rewriting historical reports.
