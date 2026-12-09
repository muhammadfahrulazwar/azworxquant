# AZWORXQUANT - V6 ENGINEERING KICKOFF (V6-00)

Read the attached MASTER PRD V6.0 and MASTER PLAN V6.0 in full. These are management's new direction: integration-first, scalping-first, paper/backtest-only. This is an implementation mission, not another planning exercise.

Repository: https://github.com/muhammadfahrulazwar/azworxquant
V5 observed feature head: `1db6e5a02978edcee084ba8ae9d378a048cce0e8` (recheck current head; do not overwrite newer work).
V5 PR #1 is draft, unmerged. Preserve V5 and its evidence. G02-B of V5 is not passed. Do not continue V5 02I or wait for V5 real data to do V6 fixture research.

## P0 - Set up the V6 branch and documents

- Inspect current branch and project state. Create or reuse `feature/v6-integration-mvp` from the latest verified V5 feature head; record source SHA. If branch exists reconcile it, do not reset or force-push.
- Store V6 PRD and plan under `docs/v6/`; add an ADR for the V6 scope, branch-specific precedence and preserved V5 safety invariants. Update branch-specific AGENTS.md; preserve historical docs, tests and the existing PR #1. Do not merge.
- Reuse existing candidate registry (43 inherited entries) and add LEAN as fallback. Record disposition and exact revisions only for audited candidates. Do not clone all repositories into the application or merge unrelated histories. Keep reference checkouts separate outside the project tree; no blind scripts or bulk installation.

## P0 - Make a real engine example run

Primary candidate: https://github.com/nautechsystems/nautilus_trader
Fallback only if necessary: https://github.com/QuantConnect/Lean

1. Inspect official releases, platform wheels, exact license, notices, dependency and security surface. Nautilus v1/v2 transition is material: use a compatible verified published version and matching docs. No silent prerelease adoption or paid service. If only a release candidate is viable, disclose it and seek management approval before runtime adoption. An isolated smoke test may evaluate candidates without approving deployment.
2. Use authorized local/cloud test environment, isolated venv, no live credentials. Reuse prebuilt wheels if appropriate. Clone only relevant upstream reference repository at exact commit, or use pinned package and matching source. If network is blocked, use authorized environment rather than repeatedly retrying DNS; do not bypass access restrictions.
3. Run one upstream backtest example, ideally FX quote ticks. Record command, installed version, source/sample provenance, exact exit status and output. This is evidence, not an XAU profitability claim.
4. Implement only a thin engine adapter and a minimal XAU/USD synthetic bid/ask fixture. Validate price precision, instrument metadata, UTC event clock, spread, one simulated long order/fill or no-fill, explicit fees/latency, independent expected accounting, deterministic repeat, and absence of any live order path. Use the engine's existing simulator rather than create a competing full simulator.
5. Do not install or activate MT5 execution adapters, wallets, live venues, agents, forecasting models or dozens of other dependencies. Do not silently swap engine. If primary cannot run, document exact blocker and test LEAN fallback if feasible. If neither passes, report rather than start a new full framework from scratch.

## P0 - Prepare narrow real data readiness (V6-01)

XAU/USD is the initial research market. Long/flat virtual only, tick bid/ask, M1/M5 signals and M15 context. No real orders, leverage, shorts, broker trading credentials, wallet or paid service. FX, crypto and Solana memecoins are later, separate lab scopes.

Evaluate first one permitted HistData Generic ASCII XAU/USD tick file: https://www.histdata.com/f-a-q/ and https://www.histdata.com/f-a-q/data-files-detailed-specification/. Review current terms, private research/retention rights, source provenance, timezone and access eligibility before downloading. Free is not blanket permission. No bulk scraper or paid FTP. Alternatives are permitted Dukascopy export UI or user-provided authorized MT5 tick export (not a live connector). Do not accept terms for owner. Stop after exact owner action if unavailable.

Build only the file import boundary needed for the first dataset or a representative synthetic fixture: QuoteTick, InstrumentSpec, UTC calendar and data provenance, bid/ask validation and same-timestamp tick identity. Reuse V5 raw/hash/manifest/replay components where appropriate. Do not apply BTC hourly/24-7 continuity assumptions to gold. Do not claim synthetic data as real. No need for full-year collection in kickoff. Real-data gate remains BLOCKED until actual evidence.

## P0 - Testing and delivery

- Preserve legacy V5 offline regression and existing safety assertions. Add engine-specific tests on supported platforms, including quote-side fill, no-lookahead/known event order, deterministic repeat and no live route. If engine not available in local environment, be explicit and use authorized CI; do not fabricate results.
- Record exact upstream revisions, package/weight/data license and dependency hashes when adopted, test counts, CI runs and supported environment. Do not claim security certification. Retain no-secrets and paper-only guardrails.
- Commit and push to V6 branch only. Open/update one draft V6 PR targeting develop, clearly noting inherited V5 changes, no merge or deployment. Do not change V5 draft PR #1.
- Stop after V6-G0 engine smoke and feasible V6-G1 readiness. Do not start the full strategy/risk/dashboard/AI or market expansion unless management approves next batch. Never prioritize adding more repos over executing one working example.

## Mandatory deliverable

Create `AZWORXQUANT_V6_PHASE_00_IMPLEMENTATION_REPORT.md` in Indonesian as an actual downloadable file, and save a copy under `docs/v6/reports/`. If attachment unavailable, give exact verified GitHub report URL. Report even if blocked.

Include:
1. Executive summary, selected engine and rationale, V5 baseline and latest implementation SHA.
2. Reference repos actually cloned / not cloned, exact revision, versions, license and provenance, dependency review and resource constraints.
3. Actual upstream example command and result, actual XAU synthetic/authorized-data smoke evidence, fill and accounting checks, deterministic repeat, no-live safety evidence.
4. Data source rights/access, coverage, provenance, and real vs fixture distinction.
5. Files changed, reused V5 components and exact CI/local results; report-only commit separate.
6. Branch, draft PR and CI links; V6-G0 and V6-G1 verdict PASS/FAIL/BLOCKED; concrete next action, unresolved risks and decisions without explicit owner guidance.

Return a concise summary and the report attachment/link. Execute available work instead of returning a new plan. No real trades, paid services, unauthorized downloads, secrets, bypass, fake evidence, automatic strategy promotion or live deployment.
