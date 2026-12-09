# Master Research Database

Canonical machine-readable register: `docs/research/candidates.json`. The entries consolidate the supplied 7 December desk report and the earlier PRD. Scores are inherited subjective engineering scores (not profitability). Unknown fields explicitly null or pending. Only Indodax public documentation and NautilusTrader repository were reopened this batch; other source links are from the report or explicitly unverified leads. No repository code execution/audit, pinned versions, reproducibility or dependency clearance is implied. Do not auto-install any candidate.

Decision categories: SELECT = design target subject to adoption gate; FALLBACK = comparison; REFERENCE = design only; EXPERIMENT/PHASE LATER/DEFER = later; REJECT = not approved in stated role; UNVERIFIED = hold. Code, weights and data licenses distinct; check revision at adoption. Fields: identity, canonical source, category, verification date, source evidence, code/model/data licenses, maintenance, paper/live scope, credentials, CI, security surface, risk, reproducibility, effort, score, decision, audit status and open questions.

Research methodology links: [Deflated Sharpe Ratio](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2460551), [Agent Market Arena](https://arxiv.org/abs/2510.11695), [AI-Trader](https://arxiv.org/abs/2512.10971), [Kronos](https://arxiv.org/abs/2508.02739), [Chronos](https://arxiv.org/abs/2403.07815). These are pointers from the prior report, not reproduced benchmarks. Andra [legal notice](https://andramarkets.com/legal/) is a restriction reference. For later legal review see [OJK POJK 27/2024](https://ojk.go.id/id/regulasi/Pages/POJK-27-2024-AKD-AK.aspx) and amendments/updated whitelist. No legal or performance certification.

## Inventory (42 entries)

| ID | Candidate | Score | Decision |
|---|---|---:|---|
| RES-001 | Indodax | — | DEFER / inactive |
| RES-002 | CCXT | 90 | DEFER |
| RES-003 | NautilusTrader | 86 | DEFER |
| RES-004 | Lightweight Charts | 84 | SELECT |
| RES-005 | Freqtrade | 82 | FALLBACK |
| RES-006 | Qlib | 78 | PHASE LATER |
| RES-007 | Vibe-Trading | 76 | REFERENCE |
| RES-008 | Hummingbot | 75 | DEFER |
| RES-009 | Kronos | 72 | EXPERIMENT |
| RES-010 | FinRobot | 70 | REFERENCE |
| RES-011 | RD-Agent | 69 | PHASE LATER |
| RES-012 | TradingAgents | 64 | REFERENCE |
| RES-013 | Condor | 63 | DEFER |
| RES-014 | FinRL | 61 | DEFER |
| RES-015 | Flowsurface | 60 | REFERENCE |
| RES-016 | TimesFM 3 | 54 | REJECT PROD |
| RES-017 | TimesFM 2.5 | — | EXPERIMENT |
| RES-018 | OpenBB | 45 | REJECT CORE |
| RES-019 | Andra Markets | 35 | REJECT FEED |
| RES-020 | FinGPT | — | DEFER |
| RES-021 | LangAlpha | — | REFERENCE |
| RES-022 | ai-hedge-fund | — | REFERENCE |
| RES-023 | Day Trader Skill | — | REFERENCE |
| RES-024 | TradingView Indicator for AI Agents | — | REFERENCE |
| RES-025 | JaneStreetETC22 | — | UNVERIFIED |
| RES-026 | Smart Money Concepts | — | EXPERIMENT |
| RES-027 | Textual | — | REFERENCE |
| RES-028 | Chronos | — | EXPERIMENT |
| RES-029 | Gemini-TradingAgents | — | UNVERIFIED |
| RES-030 | Claude Code | — | REFERENCE |
| RES-031 | OpenMausBot | — | DEFER |
| RES-032 | Hermes | — | DEFER |
| RES-033 | Graphify | — | DEFER |
| RES-034 | PumpPortal | — | DEFER |
| RES-035 | Helius | — | DEFER |
| RES-036 | DEX Screener | — | DEFER |
| RES-037 | DuckDB | — | SELECT |
| RES-038 | Polars | — | SELECT |
| RES-039 | FastAPI | — | SELECT |
| RES-040 | Obsidian | — | REFERENCE |
| RES-041 | SQLite | — | SELECT |
| RES-042 | HftBacktest | — | DEFER |


02E owner amendment (2026-12-07): Binance Vision BTC/USDT spot hourly is the selected historical research candidate; no IDR conversion or equivalence. Indodax inactive; live WebSocket, CCXT, NautilusTrader formally deferred and not G02 prerequisites. G02-A requires engineering, regression and security evidence; G02-B requires permitted real data, verified semantics, manifests and replay. Neither gate is approved merely by this amendment. See ADR 0005 and 02E report. No live execution, paid service, private credentials or Phase 03.


02F (2026-12-07): historical monthly resume journal, fixture archive-to-Parquet/restart tests, OSV package scan and CycloneDX candidate inventory added. OSV job 146506497703 returned zero findings for DuckDB 1.4.4 and websockets 16.0; PyPI digest matches verified for Linux CPython 3.13 wheels. No native binary or attestation clearance. Real acquisition remains gated on owner terms/eligibility and independent security approval; do not use hosted runners to circumvent restrictions. No Phase 03. See 02F report for exact evidence.
