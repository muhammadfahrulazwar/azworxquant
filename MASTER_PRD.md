# AZWORXQUANT — MASTER PRD v5.0
**Self-Evolving Trading Intelligence** | 7 December 2026 | Specification baseline | Owner: Azwar

## 1. Product and problem
A local-first research and automated paper-trading platform that can observe, remember, reflect, learn and evolve, while separating experiment proposals from approved runtime behavior. A reproducible system, not a guarantee of profitability. The user is a beginner operator who needs a single control dashboard, clear reasons for decisions and skips, understandable risk, and a simple startup/recovery path.

## 2. Scope freeze and precedence
Latest deep-research blueprint (7 December 2026) supersedes the 30 November v4 Solana-first and earlier BTC perpetual plans. Existing documents remain historical and must not be overwritten. MVP: Binance Vision historical public archives, BTC/USDT spot, hourly closed candles, private noncommercial historical research, long/flat, paper only; no short, leverage, wallet, private API or real-money order path. No paid services without explicit approval. ETH market replication requires separate scope review; Pump.fun is an isolated later research branch. An AI agent never owns an execution capability.

| Earlier v4 decision | v5 disposition |
|---|---|
| Pump.fun + PumpSwap | defer, retain dedicated future lab |
| Rust custom hot-path runtime | Python modular monolith; NautilusTrader Rust-backed adapter subject to integration gate |
| PostgreSQL | local SQLite transactional ledger + Parquet/DuckDB historical store; migrate only if justified |
| APEX LLM structured proposal | research-plane hypothesis only; no runtime order |
| 12 logical roles, OpenMausBot/Hermes bake-off | defer orchestration; nine candidate logical roles, not permanent processes |
| Obsidian, Graphify, learning DNA | retain Markdown evidence; graph tool optional after evaluation |
| SOL limits/TP/SL and latency targets | archive; not applicable to hourly BTC paper |
| Docker/VPS | local first; gated container and deployment later |

## 3. Requirements
| ID | Priority | Acceptance |
|---|---|---|
| AQ-R01 | P0 | strict paper config, offline doctor, deterministic synthetic replay; local CI tests |
| AQ-R02 | P0 | public-only adapter, endpoint-specific timestamp/volume semantics, immutable market snapshots, dedup/gap and recovery evidence |
| AQ-R03 | P0 | B0 cash, B1 buy-and-hold, S1 low-parameter trend strategy; frozen OOS split, cost sensitivity and lookahead tests |
| AQ-R04 | P0 | independent deterministic risk decisions; versioned policy; fail closed; rejection produces no order |
| AQ-R05 | P0 | paper fill, accounting, reconciliation, idempotency, crash recovery, persistent kill switch |
| AQ-R06 | P0 | local operator dashboard with clear real-market vs simulated-trade labels and state, freshness, evidence |
| AQ-R07 | P1 | continuous forward paper run; health, restart, alerts, backup/restore tests |
| AQ-R08 | P1 | independent model comparison; calibration, walk-forward, baseline metrics and all trial counts |
| AQ-R09 | P1 | prediction ledger, blind reflection, Museum of Failures, Experience Replay, Knowledge DNA, contradiction and retention tests |
| AQ-R10 | P1 | sandboxed candidate research, champion/challenger, frozen evaluator; owner approves activation and can roll back |
| AQ-R11 | P2 | optional Graphify/agent harness, alternative asset/adapters, order-flow research |
| AQ-R12 | P2 | separate live feasibility spec, legal/data/venue/security review, explicit human authorization; not shipped here |

## 4. User workflow
Operator starts local runtime; sees OBSERVE_ONLY/ready/halted and data source. Valid closed bars become timestamped features. Approved strategies produce LONG/FLAT signal; independent risk checks and paper venue simulate subsequent eligible fills. Audit journal records decision, version, reason, costs, no-fill and outcome. Dashboard shows separate data health, simulated equity, exposure and research verdict. Kill switch prevents new paper orders; any open simulated position stays visible. Recovery requires reconciliation and operator rearm, never silent automatic resumption.

## 5. Engineering acceptance vs economic acceptance
Engineering: deterministic replay; no unresolved gaps in admitted datasets; no duplicate ledger effects; no unauthorized capabilities; exact decimal accounting; recovery verified. Economic: net performance after costs, relevant baseline comparison on pre-registered holdout; drawdown, turnover, exposure, trade count, per-regime robustness, DSR where appropriate. No profit or win-rate target promised. FAIL/INCONCLUSIVE is a valid outcome. Candidate not promoted if evidence fails or is insufficient.

## 6. Learning model
Observe -> predict before outcome -> record result and counterexamples -> blind reflection -> proposed knowledge -> independent test -> approval -> versioned activation. Keep losers, skips, no-fills, outages and failed experiments. Record provenance, as-of time, model/prompt/data/config/code hash, uncertainty and expiry. Never allow candidate agents to edit the final holdout, evaluator, active risk limits, or live permissions. Obsidian reads curated Markdown, not runtime trading state. Optional graph retrieval must beat simple text/SQL baseline.

## 7. Technical direction and gates
See ARCHITECTURE.md, DATA_SPEC.md, STRATEGY_SPEC.md, RISK_POLICY.md, SECURITY.md and TEST_PLAN.md. Initial software v0.1.0 is a dependency-free offline vertical slice, not the final runtime. Pin and audit dependencies as adopted. No third-party code bundled. Human decisions: publishing/license, spending, activation of changed strategy/policy, future live path.

## 8. Definition of MVP done
Phases 01–07 must pass acceptance evidence; operator can reproduce setup, data, backtest and paper ledger, view current state, stop and restore. Forward test sample/period pre-registered before run; technical and economic verdicts reported separately. AI/model/agent phases are independent improvements, not prerequisites for core MVP. No claim of actual trading readiness from this release.


02E owner amendment (2026-12-07): Binance Vision BTC/USDT spot hourly is the selected historical research candidate; no IDR conversion or equivalence. Indodax inactive; live WebSocket, CCXT, NautilusTrader formally deferred and not G02 prerequisites. G02-A requires engineering, regression and security evidence; G02-B requires permitted real data, verified semantics, manifests and replay. Neither gate is approved merely by this amendment. See ADR 0005 and 02E report. No live execution, paid service, private credentials or Phase 03.
