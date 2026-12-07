# Master development plan v1.1

Phases retain the 7 December approved roadmap. Each gate is evidence-based, not a calendar promise. A later phase cannot silently bypass a prior safety gate.

| Phase | Scope | Required evidence / gate | Status |
|---|---|---|---|
| 00 | Discovery | desk research, candidate rationale | desk review done; adoption audits pending |
| 01 | Foundation | PRD, ADR, research register, runnable offline scaffold, tests, local commit; repository reconciliation | local baseline done; adoption/remote pending |
| 02 | Market data | public endpoint probe, source terms, timestamp/volume verification, raw snapshots, Parquet/DuckDB, replay/gap test | next; partial fixture core exists |
| 03 | Strategy lab | B0/B1/S1, cost and split manifest, deterministic backtest and independent parity | not started |
| 04 | Risk | policy version, decision matrix, property tests, fail-closed state | not started |
| 05 | Paper bot | simulated fill, durable ledger, reconciliation, crash/idempotency and kill switch | not started |
| 06 | Dashboard | React/TS and read/control API, provenance labels, accessibility | not started |
| 07 | Paper soak | forward operations and recovery evidence; locked protocol | not started |
| 08 | Model lab | Kronos/Chronos/Qlib comparison against baseline, model license | not started |
| 09 | Agent lab | isolated roles, no execution, prompt-injection and cost controls | not started |
| 10 | Learning | approved memory/candidate registry, independent promotion and rollback | not started |
| 11 | Expansion/live feasibility | separate authorization, current regulator/venue review | locked |

Phase 01 has no external runtime dependencies. Phase 02 starts with read-only Indodax endpoint compatibility and rights audit, then pins a tested Python dependency set. Offline tests must stay runnable. Hardware and target OS are unknown; no purchase decision. GitHub publication/remote history is unresolved. Local-only work does not imply remote CI or owner device compatibility.
