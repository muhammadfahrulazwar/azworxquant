# AZWORXQUANT V6.3 — Continuation 07

Status: PARTIAL / BLOCKED — NOT ACCEPTED. Baseline ce1e6133a59784f3b29db4c32fda85311e641840; start 014e7e8632b57bbeaa5104ccc38b610df575eee4; implementation 6e78b9f06a5052c0308de43c2ab648c99f9ac71c. D01–D06 unchanged; D07 preserved. No merge/deploy/publish/real money/external inference/historical admission.

## Commit dan bukti

- afb68bb3a24419a80ec7223f85ca317b7f12cb22: offload emergency stop via asyncio.to_thread, coalesce/shield pending task, deny competing route mutations, failure remains pending until explicit successful stop. Local baseline event loop blocked until watchdog releases real RLock; corrected heartbeat responsive. Full route tests verify SQLite latch and generation invalidation. Foundation 48649323981: 17/17.
- 92132412a0b087b54c3c4d27739b999763e7f304: D07 explicit resume with original backup identity and exact validated candidate; no automatic marker clearing. Real subprocess exit=73 after fsync/link/replace/before marker unlink. Baseline link/replace/marker cases remain quarantined but cannot resume; corrected all four resume explicitly. Existing local recovery 9/9. Three immediate ownership reacquire cycles while old child alive; hosted Windows test passed. Foundation 48649566187: 17/17. No power-loss durability claim.
- 802d16fb89023aef775537626ef6a319081bd97e: six immutable synthetic/example resources, package metadata, clean non-editable wheel + installed CLI smoke. Foundation 48650167471: 9 PASS / 8 FAIL Windows. Reproduced Git autocrlf: copied JSON CRLF altered digest while original fixtures forced LF.
- 6e78b9f06a5052c0308de43c2ab648c99f9ac71c: explicit LF for immutable JSON; original blobs/digests unchanged. Foundation 48650556573: 16/17 PASS, 0 FAIL, 1 pending at documentation snapshot. All four installed Terminal smoke jobs passed (95 wheel files each): L3.12 149524488940, L3.13 149524488959, W3.12 149524489171, W3.13 149524489207. Outside checkout, hash-pinned dependencies, privacy allowlist, help, authenticated health/security/datasets/providers, disabled sample, static bytes, process exit and lock reacquire. Windows termination is not graceful-shutdown proof.

## Batas packaging

Seven of twelve audited checkout-relative references migrated. Five deliberately remain: protected native pin in admission.py, protected external-partition manifest in forecast_data.py, workspace boundary in tick_import.py, two historical provenance references in market_data/archive_run.py. No private data, credentials, restricted datasets or admission evidence bundled. Full installed worker/research/native gate NOT_RUN.

## Verification closure

Original three checkpoints 79b0be8 run 48595920162, dd42f37 run 48596997940, 014e7e8 run 48599877614: 17/17 each. 73/73 baseline protected Git blobs identical; original Requirement 11.5 and P10 identical. Audit 58 skips: see separate file. Pyrefly NOT_RUN: no executable/module locally, pip cache unavailable (permission), no approved checker-specific version/hash identified; pyproject python-version is not checker pin. Full repository clone blocked by DNS in local environment; local reproductions isolated extracted code/harness, not full pinned suite. Hosted CI provides full route/OS tests. No invented type diagnostics.

RiskPolicy max_entries remains field(default=4, init=False); constructor interpretation requires owner clarification, not changed. Mission20 result-button timeout, Mission21 observations/critique/maximum_cycle_count, Mission22B PowerShell child timeout, Windows readiness while process running: root causes unresolved and distinct; no timeout increases, test assertion weakening or disabled tests. D03 separate owner decision. Original 29 register: 4 core/code/process satisfied, 12 partial/unverified, 5 blocked, 6 not started, 2 deferred. Full acceptance remains open.
