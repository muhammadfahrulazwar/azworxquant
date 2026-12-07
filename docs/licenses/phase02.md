# Phase 02 dependency review (2026-12-07)

Candidate pins, not approved runtime: DuckDB 1.4.4 (MIT, https://pypi.org/project/duckdb/1.4.4/; package metadata, Parquet built in; no optional extras); websockets 16.0 (BSD-3-Clause, https://pypi.org/project/websockets/16.0/; PyPI lists provenance for all release files, supports Python 3.12/3.13). The isolated fixture workflow may install binary wheels of these exact versions. No credentials, network data or order capability used in tests. No hash lock or full source/binary audit yet; package metadata is not an attestation verification. Security scan result must be separately recorded; not automatically cleared.

Evaluation only: Polars 1.35.2 (MIT, https://pypi.org/project/polars/1.35.2/; native runtime dependency, 3.12/3.13 classifiers); no features required by Phase 02, defer to measured workload. CCXT 4.5.96 (candidate, https://pypi.org/project/ccxt/; source https://github.com/ccxt/ccxt/blob/master/python/ccxt/indodax.py); MIT project, upstream adapter invokes history_v2 and converts normalized numbers; shared source is not independent venue data. No installation or live comparison. NautilusTrader 1.231.0 (LGPL-3.0-or-later, https://pypi.org/project/nautilus-trader/1.231.0/; stable v1 candidate with CPython 3.12/3.13 Linux x86_64 glibc 2.35+ and Windows AMD64 wheels; large native dependencies and license obligations; no import/build performed). Do not integrate v2 RC or any execution code.

Owner project license and owner platform remain unknown. Require exact wheel hash/provenance verification, dependency graph, license review, vulnerability scan, and independent adoption approval before real operation.

02C: candidate requirements now contain SHA-256 wheel allowlist and CI uses --require-hashes. No version changes. Hash pinning is not vulnerability or attestation clearance; see report for execution evidence.


02E owner amendment (2026-12-07): Binance Vision BTC/USDT spot hourly is the selected historical research candidate; no IDR conversion or equivalence. Indodax inactive; live WebSocket, CCXT, NautilusTrader formally deferred and not G02 prerequisites. G02-A requires engineering, regression and security evidence; G02-B requires permitted real data, verified semantics, manifests and replay. Neither gate is approved merely by this amendment. See ADR 0005 and 02E report. No live execution, paid service, private credentials or Phase 03.


02F (2026-12-07): historical monthly resume journal, fixture archive-to-Parquet/restart tests, OSV package scan and CycloneDX candidate inventory added. OSV job 146506497703 returned zero findings for DuckDB 1.4.4 and websockets 16.0; PyPI digest matches verified for Linux CPython 3.13 wheels. No native binary or attestation clearance. Real acquisition remains gated on owner terms/eligibility and independent security approval; do not use hosted runners to circumvent restrictions. No Phase 03. See 02F report for exact evidence.


02G (2026-12-07): security review fixes verified at aa80350222052fa59835bcd6bb2eb205d1680de1, CI 47784450332: 8/8 regression matrix and security job success; all nine pinned wheel digests, license metadata and publisher attestations verified, OSV zero findings for two packages. Proposed narrowly scoped adoption remains pending independent management approval. Owner terms/access eligibility not confirmed; no real acquisition. G02-A technical evidence complete for limited scope, approval pending; G02-B blocked. See 02G report.
