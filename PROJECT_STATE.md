# Project state — 7 December 2026

- Spec: v5.0; offline software: v0.1.0; Phase 01 local foundation delivered, remote/complete adoption gate still open.
- Existing library PRD v4.0 and implementation roadmap read/reconciled; v4 explicitly a preimplementation specification. Earlier plan was BTC perpetual before Solana. Preserve historical docs.
- GitHub search for `azworxquant user:muhammadfahrulazwar` and installed repositories returned no match; exact repo lookup returned 404. This does not prove nonexistence (access or naming may differ). No remote mutation, creation, push or deployment performed.
- Environment verified: Python 3.13.5, Git 2.47.3, Linux container. Owner machine specs and actual supported target environment unknown. No Docker executable found; no runtime installation of Polars, DuckDB, NautilusTrader or CCXT attempted.
- Local evidence: 20 unit/integration-style CLI tests passed; doctor, synthetic replay with 8 bars, and compileall passed. No actual market fetch, backtest, paper order, ledger or real profitability result. CI workflow authored, not executed remotely. No SAST, SBOM, license scan or external dependency audit performed; do not claim security certification.
- Next: AQ-201 (source rights and bounded public endpoint probe), then raw adapter/storage/replay. Keep paper-only and no paid service.
