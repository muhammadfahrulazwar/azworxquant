# Threat model & security gates

Assets: data provenance, evaluator/holdout, policy, code, model inputs, paper journal, operator control, budget and owner secrets. Trust boundaries: public provider -> parser; local replay -> strategy; proposal sandbox -> approved registry; operator -> control API; dependency registry -> build.

| Threat | Design mitigation | Verification state |
|---|---|---|
| Invalid/duplicate/out-of-order bars | strict parse, deterministic identities, halt on gaps/conflict | local fixture tests passed |
| Accidental live mode or leverage | fixed config allowlist, no order or signer code | local config/CLI tests passed |
| Malicious dependency or CI action | lockfile/hash/pinned actions, review license, SBOM, vulnerability/secret scanning | no external Python runtime deps now; scans/action resolution pending |
| LLM prompt injection/exfiltration | untrusted sources treated as data, separate process, restricted egress/FS, no secrets | design only; no LLM installed |
| Holdout leakage or tampering | read-only holdout and evaluator, independent approval, trial log | design only |
| Journal crash or repeated fill | transaction/uniqueness, persisted halt, restore/reconcile | design only |
| Control endpoint misuse | localhost binding, auth, narrow roles, CSRF where applicable, audit | design only; API absent |
| Cost escalation | no paid APIs, budgets/quotas and hard caps | config denies paid services; no billing integration |

No trading secrets or wallet integration. Do not give external code shell/network privilege simply because it is open source. Review pinned source + transitive deps before install, disable remote-code model loading unless explicitly audited, isolate experimental runs. Never publish raw data or credentials. Before sharing remotely, review code license, data terms and secret scan. On suspected leak stop affected process, revoke exposed credentials through owner, preserve redacted evidence and investigate; no live rearm.


02E owner amendment (2026-12-07): Binance Vision BTC/USDT spot hourly is the selected historical research candidate; no IDR conversion or equivalence. Indodax inactive; live WebSocket, CCXT, NautilusTrader formally deferred and not G02 prerequisites. G02-A requires engineering, regression and security evidence; G02-B requires permitted real data, verified semantics, manifests and replay. Neither gate is approved merely by this amendment. See ADR 0005 and 02E report. No live execution, paid service, private credentials or Phase 03.


02F (2026-12-07): historical monthly resume journal, fixture archive-to-Parquet/restart tests, OSV package scan and CycloneDX candidate inventory added. OSV job 146506497703 returned zero findings for DuckDB 1.4.4 and websockets 16.0; PyPI digest matches verified for Linux CPython 3.13 wheels. No native binary or attestation clearance. Real acquisition remains gated on owner terms/eligibility and independent security approval; do not use hosted runners to circumvent restrictions. No Phase 03. See 02F report for exact evidence.
