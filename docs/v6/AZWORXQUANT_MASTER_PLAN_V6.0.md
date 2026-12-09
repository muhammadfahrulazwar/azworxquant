# AZWORXQUANT - MASTER PLAN V6.0

7 Desember 2026 | Companion to MASTER PRD V6.0 | Planning baseline (no code changes).

## 1. Execution model

Management chat owns architecture, priorities, evidence gates, and audit. Engineering chat owns implementation, checkout, tests, commit, PR, and consolidated report. Do not repeat the Phase 02 pattern of extending infrastructure indefinitely. Keep one active MVP slice and one owner-blocker list. Each batch produces runnable evidence or a narrow stop reason. If a task is blocked by external authorization, finish independent fixture work, state the exact owner action, and stop rather than start another redesign.

GitHub source: `muhammadfahrulazwar/azworxquant`. Verified V5 feature head at plan time: `1db6e5a02978edcee084ba8ae9d378a048cce0e8`; PR #1 remains draft/unmerged. Reconcile current head before any change. Proposed V6 branch: `feature/v6-integration-mvp`. V5 remains intact. V6 docs live under `docs/v6/`; use a dedicated V6 PR toward `develop` for review only, noting the inherited V5 changes; no merge without explicit approval. Never assume 02H acquired data; project state says zero real candles. V5 G02-B remains blocked, but V6 has its own clearly defined gates. A V6 synthetic slice does not satisfy V5 or V6 real-data gate.

## 2. What reuse-first actually means

We are building a composed platform, not a Git merge of unrelated histories. Keep each upstream reference checkout separate, outside the AzworxQuant worktree, and never run arbitrary code from an unreviewed repo. Reference checkout is not adoption. Do not rehost a mirror in the private repo, add dozens of submodules, copy entire bots, run upstream setup scripts blindly, or install all dependencies. Use pinned upstream release/packages behind small adapter boundaries; maintain notices, license conditions and provenance. Prefer one engine, one data reader, one feature path and one ledger. Avoid duplicate simulation, strategy, risk and UI frameworks. Only fork a narrow component when an actual required fix justifies the maintenance burden and license review permits it.

`upstreams/` outside repo, with `upstream-lock.json` in `docs/v6/` (proposed format):

```json
{
  "name": "candidate-name",
  "source_url": "canonical upstream URL",
  "revision": "verified commit SHA or exact release",
  "retrieved_at_utc": "actual timestamp",
  "license": "verified SPDX at revision; separate model/data terms",
  "role": "engine / reference / optional / deferred",
  "install_evidence": "actual command and result, or not run",
  "test_evidence": "commit/log/fixture hash, or not run",
  "risks": [],
  "decision": "candidate / adopted / deferred / rejected"
}
```

No fake clone paths, SHAs, status, or benchmark. Do not infer data/model rights from software license. Treat external README, model output, code and dataset as untrusted. Inspect license and dependency manifest, executable entry points, install hooks, network/telemetry, privileged operations, secrets and live routes first. Fetch public repositories only through authorized network; no bypass. Run in a clean venv/sandbox, no private keys, no account with order rights, no production deployment. Record exact revision, file hashes, runtime version, command, exit code and output.

## 3. Engine selection: first engineering batch

| Candidate | Role | Why | Decision test |
|---|---|---|---|
| NautilusTrader | Primary candidate | Event clock, quote ticks, simulated execution, portfolio, Rust/Python | Pin compatible published build; verify upstream example, XAU instrument mapping, tick precision, cost/fill semantics, no live imports/initialization, clean Windows or Ubuntu x64 run |
| LEAN | Fallback | Multi-asset engine, Apache-2.0 | Only run spike if primary fails; check local C#/Python runtime, cost/data entitlements, instrument and quote support |
| Smart Money Concepts | Feature reference | Existing ICT/SMC patterns | Not required for baseline; audit causality and license before adapting |

Nautilus latest upstream documentation describes a v2 release-candidate transition; do not assume v2 stable or assume the v1 final release is supported indefinitely. Inspect current release metadata and platform wheels; do not silently switch to pre-release. If a pre-release is the only viable candidate, report explicit trade-off and management approval requirement. Use matching version docs. Python 3.13 x64 is proposed, not verified on owner machine. Preserve existing V5 offline CI on Python 3.12/3.13; V6 engine-specific CI may use only versions proven supported. A single compatible platform is enough for an initial fixture smoke; report restrictions. Do not buy VPS or cloud data.

Selection evidence checklist: install/import and run upstream deterministic example, minimal XAU synthetic quotes through instrument/engine, round-trip one simulated order/fill or no-fill with explicit costs and known bid/ask expected result; independent accounting calculation; no outbound trading endpoint; exact seed/replay hash on repeat; clean startup and dependency review. Record runtime/resource measurements on actual environment rather than claim latency targets. If no engine passes, stop with comparison and concrete blocker. A tiny pure Python reference harness may validate calculations, not become a second production engine or a pretext for weeks of infrastructure.

## 4. Candidate integration register (43 inherited entries + LEAN)

Inherited register retrieved from V5 head at plan time. This is disposition planning, not a new full license/code audit. Known URLs are in `docs/research/candidates.json`; unknown identity remains unknown. Primary sources for primary/alternative engine, SMC and crypto framework checked 7 Dec 2026; other entries retain provisional status. No clone has been executed.

| Candidate | V6 role | Batch / action |
|---|---|---|
| NautilusTrader | Engine primary candidate | V6-00 spike; use dependency if passed |
| LEAN (new) | Engine fallback | V6-00 only if primary fails |
| Smart Money Concepts | Causal market structure reference | V6-04 audit/adapt; delayed pivot confirmation |
| DuckDB | Optional verified catalog query | V6-01 reuse exact reviewed artifact after scope check |
| SQLite | Durable virtual ledger/journal | V6-02 reuse standard library, tests |
| Lightweight Charts | Local chart UI candidate | V6-03 inspect notice/license and pin |
| FastAPI | Local API candidate | V6-03 only if UI needs it |
| Textual | Lightweight CLI/TUI reference | V6-03 optional; choose CLI first |
| Polars | Optional feature computation | V6-04 only on measured bottleneck |
| Freqtrade | Crypto strategy/benchmark (GPL) | V6-08 standalone, no copy into core |
| CCXT | Public crypto data adapter | V6-08 separately audited |
| Hummingbot | CEX/DEX crypto framework | V6-08 sandbox; no live connector |
| Condor | Agent/harness reference | V6-08 defer |
| Binance Vision | Existing BTC/USDT archive | Preserve V5; future crypto research under separate rights gate |
| Indodax | Inactive legacy | No new work or contact |
| Qlib | Quant research comparison | V6-05 offline only |
| Kronos | Forecast model candidate | V6-05 exact weight/data rights & calibration |
| Chronos | Forecast model candidate | V6-05 exact release/weights required |
| TimesFM 2.5 | Forecast candidate | V6-05 verify model terms and provenance |
| TimesFM 3 | Restricted model lead | Reject unapproved production/self-host use; revisit exact terms only if needed |
| RD-Agent | Candidate proposal lab | V6-06 frozen evaluator, no active policy changes |
| TradingAgents | Agent design reference | V6-06 not in runtime decision hot path |
| FinRobot | Financial research workflow reference | V6-06 optional |
| FinGPT | Sentiment reference | V6-06 model/data provenance gate |
| FinRL | RL research candidate | V6-06 defer until faithful simulator |
| ai-hedge-fund | Agent pattern reference | V6-06 never order authority |
| Vibe-Trading | Agent workflow reference | V6-06 security review only |
| LangAlpha | Agent UI/research pattern | V6-06 optional |
| Day Trader Skill | Workflow reference | V6-06 unverified version/permission; not runtime |
| TradingView Indicator for AI Agents | Feature/UX reference | V6-04 provenance/license/causal tests |
| JaneStreetETC22 | Unverified lead | Identify exact repo before fetch; not dependency |
| Gemini-TradingAgents | Unverified lead | Identify exact repo before fetch; not dependency |
| Claude Code | Development tool lead | Optional dev tooling, no runtime adoption or spend |
| OpenMausBot | Agent harness lead | V6-06 verify identity first |
| Hermes | Agent harness lead | V6-06 verify identity first |
| Obsidian | Knowledge viewer | V6-07 optional; Markdown works without it |
| Graphify | Graph retrieval lead | V6-07 verify identity and benchmark vs simple retrieval |
| OpenBB | Research reference | Not core, exact status/license recheck before adoption |
| Andra Markets | Reference only | No scraping, feed or training use without permission |
| Flowsurface | Visual/orderflow reference | V6-08 no GPL code copy into core |
| HftBacktest | Microstructure research lead | V6-08 verify canonical project, data and license first |
| PumpPortal | Solana data/venue candidate | V6-08 cost/rights/rate review; no keys/orders |
| Helius | Solana infrastructure candidate | V6-08 cost/rights review |
| DEX Screener | Solana discovery candidate | V6-08 data terms/limits gate |

Count note: the V5 register has 43 entries (TimesFM 2.5 and 3 count separately; one LEAN alternative added). Use the machine-readable inherited registry as source of truth rather than treat this table as proof of license/availability. Candidate source URLs with exact canonical identity should be copied only after verification. Multiple tools are not a measure of system intelligence.

## 5. Phase plan and gates

| Phase | Work package | Exit evidence |
|---|---|---|
| V6-00 - Integration kickoff | Reconcile V5, create separate branch, pin one engine, run example and quote/fill smoke, compare fallback only if needed | V6-G0: executable engine example and minimal paper-only smoke; actual revision and license/dependency evidence; or explicit blocker |
| V6-01 - XAU data and adapter | Permitted single file/session import, tick contracts, time/calendar/spec, M1/M5/M15, immutable manifest | V6-G1: real authorized quotes, quality/spread/session report and deterministic aggregate; fixture path separately labelled |
| V6-02 - First bot vertical slice | S0 and S1, simulator and independent risk, spread/fee/latency model, ledger and replay | V6-G2: deterministic baseline, accounting parity, no-live path, risk denial, restart; technical vs economic verdict separate |
| V6-03 - Operator tools | CLI run/report/stop/recover; local dashboard only after CLI passes | V6-G3: reproduce setup, inspect simulated orders/equity and safe stop/reconcile |
| V6-04 - Strategy lab | Causal ICT/SMC, breakout, baseline comparison, locked evaluation | V6-G4: prefix invariance, chronological split, cost stress, holdout evidence, PASS/FAIL/INCONCLUSIVE |
| V6-05 - Prediction lab | One model at a time; compare classical baseline | V6-G5: rights, resource/latency, calibration and incremental OOS value, no automatic promotion |
| V6-06 - Agent research | Proposals and critique, isolated candidate experiments | V6-G6: no order/tool rights, injection controls, all trial evidence, owner promotion gate |
| V6-07 - Learning & forward paper | Prediction journal, failures, candidate review, rollback; permitted forward paper soak | V6-G7: independent approval, repeatable learning evaluation, recovery and pre-registered soak period |
| V6-08 - Market expansion | EUR/USD then crypto liquid, then separate Solana memecoin lab | Separate per-market data, cost, precision, latency and risk gates; not an automatic live enablement |

Gate V6-G0 is intentionally small. After a passing fixture engine spike, engineering may prepare V6-G1 file importer in the same coordinated batch, even if real data permission is pending. Do not interpret smoke success as approval to skip rights or risk. No need to complete all integration candidates before one runnable baseline. A blocked data source prompts a concise owner action or permitted fallback, not automatic migration. No arbitrary percentage progress or calendar promise.

## 6. Prioritized data feasibility

| Source | Intended use | Verified from official docs | Pending |
|---|---|---|---|
| HistData Generic ASCII | First XAU tick file candidate | XAU/USD listed; tick includes bid/ask; free website download; M1 based on bid | Terms/retention, provenance, source timezone vs actual data, file content/coverage, lawful access |
| Dukascopy export UI | Alternative tick file | Free export tool and tick history documented | Rights/terms and actual gold selection; no bulk automated scraping; no requester-pays S3 |
| MT5 broker read/export | Later actual broker-specific feed | Python tick data API and UTC note; Windows wheels | Eligible broker/terminal, data rights, symbol/contract/cost and account safety; read only |
| Engine sample / synthetic | Engineering smoke | Upstream FX example documented | Actual sample license; synthetic never economic proof |

Start with one authorized session/file rather than a year of data, avoid full-market download. For history used in actual economic tests, use sufficient periods/regimes with pre-registered split and consistent venue. Use data hash, acquisition metadata, terms evidence, UTC and field mapping, data source identity. No raw prices published to repo or third-party service without permission. If permission not clear, stop acquisition and ask owner exactly what is needed. No geographic bypass, login/terms acceptance on behalf of owner, subscriptions, or paid APIs. Do not treat free downloads as blanket commercial license.

## 7. Anti-overengineering rules

- Use existing engine capabilities; implement only glue, independent risk policy, operator workflow and evidence that the engine does not cover.
- No multi-engine hot path, no multiple agents or models in V6-00 through V6-02, no graph database, no Kubernetes, no broker integration, no custom Rust core unless evidence warrants a later ADR.
- Test the vertical slice first: one instrument, one strategy, one data file, one report. Then add features only when their acceptance criterion is explicit.
- Quantitative correctness first: no lookahead, no synthetic data as real, no midpoint fills, no fabricated order book/depth, no guaranteed P&L. A negative/ inconclusive strategy result is valid evidence.
- Keep regression CI for legacy paths. A new dependency should not silently fail all legacy offline jobs. New engine tests use supported platform-specific job(s), exact actual skips and dependency review. Distinguish remote from local tests and test-count executions from unique cases.
- User's prior desire for speed does not authorize real leverage or memecoin orders. No real-money execution, broker order route, wallet, secrets, budget increase, merge or deploy in this milestone.

## 8. Reporting contract

For each engineering batch return a concise summary and `AZWORXQUANT_V6_PHASE_XX_IMPLEMENTATION_REPORT.md` actual downloadable Markdown (Indonesian), same content under `docs/v6/reports/`. If attachment unsupported, use exact verified GitHub file URL. Include baseline/head/implementation/report SHA, branch and PR links, source/revision inventory, actual run commands, stdout/logs/evidence hashes, files changed, fixture vs actual market data, licensing/security findings, exact CI and test counts, decisions and risks, gate PASS/FAIL/BLOCKED, exact blocker and next action. Do not fabricate self-referential report commit SHA. Never claim tests or data verified without evidence. Preserve historical V5 reports.

## 9. Immediate execution directive

Use companion kickoff prompt for V6-00 and limited V6-01 readiness. The engineering agent should first run the selected engine, not spend another batch merely writing infrastructure or reviewing all 43 candidates. Stop after an independently auditable report. Management evaluates evidence before risk and strategy phases. All recommendations in this plan are proposals; no actual repo downloads, code integration, data acquisition, tests or financial orders performed by management in this task.
