# Test plan & gate evidence

Phase 01 implemented `unittest` suite, CLI doctor and synthetic replay. Run `python -m unittest discover -s tests -v`, `python -m azworxquant doctor`, `python -m azworxquant replay fixtures/synthetic_btc_idr_1h.jsonl`. Local tests use Python 3.13; CI matrix Linux/Windows 3.12/3.13 passed on baseline (47773830002, 47773837905; 8 jobs). Future dependencies require pinned reproducible test environment.

| Gate | Required tests | Status |
|---|---|---|
| G01 | closed bar shape, UTC, decimal bounds, same identity, replay hash, gap/conflict, reject live config | local passed |
| G02 | public response schema, units, current-bar exclusion, pagination/coverage, rate limit/reconnect, raw integrity, Parquet crash/replay, real provenance | pending |
| G03 | no lookahead, chronological split, frozen holdout, baseline, fee sensitivity, parity, repeated output | pending |
| G04 | stale/expired/over-cap rejection, cash and quantity invariants, fail closed | pending |
| G05 | exact accounting, order uniqueness, partial/no fill, persisted halt, crash and reconciliation | pending |
| G06 | API auth, real vs paper labels, accessibility, responsive UI, kill switch tests | pending |
| G07 | forward operations, backup restore, interruption, no unresolved incidents | pending |
| G08+ | model licenses, comparison, isolation, adversarial content, as-of memory, candidate rollback | pending |

Each run records command, version, config/data hash, environment, failures and artifacts. Record skipped tests as skipped, never change expected values merely to pass. Use property-based and fault injection when execution added. Technical PASS not economic PASS. No supply-chain audit claim from local test output.

Phase 02B tests: raw integrity and failure, malformed JSON, decimal, gap/conflict, receipt order, retry, stream protocol and restart checkpoint, optional candidate Parquet verification. Candidate CI must fail if dependency required but unavailable; no public endpoint requests. See report for actual results, not just defined tests.

02C adds stale/incomplete checkpoint and acknowledgement bypass regression checks. Candidate installation must use exact wheel hashes; required tests must not skip. CI results are recorded in report.


02E owner amendment (2026-12-07): Binance Vision BTC/USDT spot hourly is the selected historical research candidate; no IDR conversion or equivalence. Indodax inactive; live WebSocket, CCXT, NautilusTrader formally deferred and not G02 prerequisites. G02-A requires engineering, regression and security evidence; G02-B requires permitted real data, verified semantics, manifests and replay. Neither gate is approved merely by this amendment. See ADR 0005 and 02E report. No live execution, paid service, private credentials or Phase 03.


02F (2026-12-07): historical monthly resume journal, fixture archive-to-Parquet/restart tests, OSV package scan and CycloneDX candidate inventory added. OSV job 146506497703 returned zero findings for DuckDB 1.4.4 and websockets 16.0; PyPI digest matches verified for Linux CPython 3.13 wheels. No native binary or attestation clearance. Real acquisition remains gated on owner terms/eligibility and independent security approval; do not use hosted runners to circumvent restrictions. No Phase 03. See 02F report for exact evidence.
