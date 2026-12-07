# Market data fixture runbook

Run python -m unittest discover -s tests -v; python -m azworxquant doctor; python -m azworxquant replay fixtures/synthetic_btc_idr_1h.jsonl.

Optional isolated candidate test environment: python -m pip install --only-binary=:all: --no-deps -r requirements-phase02-candidate.txt; then python -m unittest discover -s tests -v. Set AQ_REQUIRE_CANDIDATES=1 for CI to reject missing candidate tests. Do not use this as production installation instructions. Check license and vulnerability evidence first.

Fixture Collector requires injected transport; RawStore verifies immutable hashes; checkpoint.save/restore selects explicit ID; Collector.recover fills only missing closed ranges and reconciles; DatasetStore.build receives SHA-256 of code/config and complete range, returns immutable manifest ID; verify/query checks raw receipts, Parquet bytes, partition and replay identity. Do not use unverified paths or glob orphan files. Faults halt the operation. Fresh checkpoint must be saved by caller after successful receipt collection; orphaned receipts require operator review.

Real Indodax request and streaming are blocked by missing rights/semantics verification. Obtain written permission covering local archival/research and retention. Then, under independent audit, verify a tiny public GET range, timestamp/volume/close behavior and limits; record terms and endpoint revision. Verify static public token digest and transport behavior; never insert private token. Do not share raw venue data or credentials.
