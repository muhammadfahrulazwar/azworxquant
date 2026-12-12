# Changelog

## V6.3 integration blocker repairs — 12 December 2026

Targeted V6.3 integration repairs handle prior-memory links in provider fallback, commit job submissions with their queued events, wait for fixture server teardown, and reuse validated synthetic quote sessions within the existing budgets.

## V6.3 Engineering Hardening (partial, 2026-12-10)

- C06: D07 approved, pure projection / strict operational validation, authenticated read-only recovery, explicit repair, persistent latch and startup ownership. Original P10 unchanged. 79b0be8 completed 17/17; dd42f37 17/17 PASS, 0 FAIL, 0 pending. No gate widening.

- Explicit fail-closed manifest and engine identity checks (1.3, V62-04).
- Redacted URL validation and process-local atomic settings updates (V62-05, CR-04).
- Package-owned analytical evidence reader with compatible CLI import (2.1).
- Serialized mutable job database transactions in one process, retaining ownership and timeout contracts (3.1).
- Serialized the fixed policy cap as a dataclass field without a new constructor input (1.2).
- Invalidated obsolete runner work during stop; distinguish stopping from confirmed termination and block clear while work is pending (V62-02, CR-02).
- Reject ambiguous/nonfinite settings JSON and gateway-incompatible saved AI URL syntax without changing authorization (V62-05, CR-04).
- Verify cross-process job database rollback and contention; retain Windows test diagnostics without relaxing timeouts (3.1, 6.1).
- Add explicit wheel metadata, packaged foundation config, CLI entry point, static allowlist and pinned clean-wheel CI (2.2, 2.3); optional installed Terminal pending.
- Add exception-safe workspace ownership cleanup and package-owned no-input admission status (3.1, CR-03, 2.1).
- Record strict legacy read behavior and its verified Property 10 incompatibility (V62-05); D07 approval pending, not accepted.
- Restore qualified/discovery imports of test helper and add bounded sanitized Mission 20 HTTP diagnostics (6.1); original timeouts/assertions preserved.
- Added focused regression tests and an independent-review report index. Final acceptance pending; no merge or deployment.

## V6.2 Professional Terminal (2026-12-10)

- Added instrument search and a persistent browser watchlist for active Binance USDT spot and authorized MT5 demo catalogs, with source-specific closed candles.
- Synchronized the chart and paper ticket selection, clearing the prior price on instrument changes and limiting the runner to the synthetic XAU/USD fixture.
- Verified and retained the MIT license from the locked implied-vol crate for the RC10 audit.
- Serialized forecast journal schema initialization across connections to prevent a SQLite lock-upgrade race on Windows.
- Pinned the isolated RC10 review build to the upstream Cargo dependency graph with the reviewed serde_json 1.0.157 change.
- Made Trading the default workspace and consolidated navigation into Trading, Intelligence, Portfolio, and Settings.
- Rebuilt the Trading layout around the price chart, watchlist, paper balances, order entry, bot controls, and a tabbed activity ledger.
- Put Council conclusions and recent decisions ahead of research evidence. Added open positions to Portfolio and grouped configuration in Settings.
- Added responsive layout and interaction checks for the new shell and updated the screenshot capture tool for the four destinations.

## V6.1 Application Integration (2026-12-10)

- Integrated the Kiro workstation with the existing Intelligence and paper Trading components on the PR #9 baseline.
- Corrected Council observation labels in Overview and Intelligence Hub.
- Added a paper execution chart that derives candles and markers from recorded fills of the selected instrument. The market chart retains its own data source.
- Recorded fill creation time in UTC for new fills and kept older orders in the journal.

## V6.1 Mission 29 — Working Product (2026-12-09)

- Added a one-click offline research preview to the Terminal overview using the existing Orchestrator.
- Show verified base-case validation fold equity, fills, win rate, drawdown, compared strategy results, forecast metrics and Council provenance without publishing holdout data.
- Restore the latest saved research job on reload; display the absence of authorized market data honestly.
- Added API and real-browser tests for the complete preview flow. No admission, provider, spend, or execution policy changed.
- Fixed ambiguous provider navigation selectors in the legacy browser test; Overview now tests both navigation entry points on desktop.

## V6.1 Mission 28 (2026-12-09)

- Added opt-in verification of provider cost receipts, including exact USD `usage.cost` accounting.

- Ran isolated TimesFM 2.5 and Kronos Mini forecasts on matched synthetic origins and added a sealed benchmark readback in Forecasting Lab.
- Added Qlib-style rank diagnostics, read-only Binance Spot metadata import, and a vintage-aware OpenBB BLS export.
- Bound Council context fingerprints to session, cycle, and role and included verified prior trials in the next Evaluator context.

- Included verified development outcomes from earlier cycles in the next Council proposal's evidence.
- Aligned the Strategy Research Lab browser test with the existing batch runtime budget.

- Added optional profile-bound reasoning effort to the OpenAI-compatible Council gateway.
- Added import of operator-reviewed BLS schedule HTML with digest validation and a local acquisition timestamp.
- Included matched-horizon statistical forecasts and their SQLite journal in the synthetic benchmark command.

## V6.1 Research Preview — main promotion preparation (2026-12-09)

- Integrated V6 into `develop` through PR #2 (`90fd62a`); 36/36 pre-merge checks and 17/17 post-merge integration checks passed.
- Updated current documentation and branch policy for the owner-authorized research-preview promotion to `main`; retained prior mission reports and package version `0.1.0`.
- Include `main` in the isolated engine candidate pull-request workflow so the promotion also receives the engine check. No application code or runtime policy changed.
- Mission 27B real-provider acceptance remains pending; all historical gates remain closed. No new license, live trading or deployment.

## V6.1 Mission 27F — Direct repository CI

- Consolidated active CI in the owner-selected public AzworxQuant repository; separate snapshot updates are discontinued.
- Expanded mandatory browser verification to four Linux/Windows Python 3.12/3.13 lanes with sanitized diagnostics, audited dependencies and synthetic parity.
- Stabilized the slow loopback timeout fixture without changing production deadlines or limits. Final hosted matrix acceptance remains pending.
- Aligned browser result waits with the synthetic worker deadline and used a bodyless POST to verify unauthenticated orchestrator rejection on Windows.
- Allowed worker startup headroom in the supervisor deadline and cancellation fixture while keeping the mock response blocked until the terminal state is verified.

## V6.1 Mission 27F

- Kept Foundation dependency-free and made the selected browser mandatory in Browser and Parity lanes.
- Canonicalized terminal artifact roots with link and traversal checks. Added per-test skip summaries and sanitized test outcomes to hosted CI.
- Verified the Linux matrix and prepared a reproducible snapshot for approval. Hosted Windows and Edge verification is pending.

## V6.1 Mission 27D

- Prepared a separate, reviewed synthetic CI snapshot for standard Linux and Windows runners without adding a project-wide license.
- Added Python 3.12 Linux and Windows greenlet wheel digests from published PyPI metadata.

## V6.1 Mission 27C

- Added staged and CI privacy checks, a source-only review export, portable fixtures, and a public-hosted synthetic CI template. Publication and Mission 27B real-provider acceptance remain pending.

## Mission 27B verification from 18f2cf0

- Passed 332 Windows tests with mandatory Edge and 14 skips after scoping the forecast browser assertion to its benchmark panel. Recorded the real-provider stop on MacroAnalyst truncation with 2,113 reconciled tokens and USD 0 in the 9Router ledger.

## V6.1 Mission 27B (2026-12-09)

- Replaced provider-authored technical proposal fields with an approved candidate ID, scoped evidence IDs, and bounded research reasoning. The Terminal now reports sanitized field-level rejections, and the Orchestrator constructs and validates the technical proposal before running an experiment.

- Added bounded, separately configurable Council and proposal output limits, OpenAI-compatible token parameter selection, and sanitized response diagnostics. Verified the seven-role workflow with a reasoning-heavy mock under the existing session budget.
- Verified the Gateway repair on Windows with mandatory Edge. The full suite passed with 331 passing tests and 14 skips.
- Recorded the bounded 9Router run from `e22139c`. Four Council roles completed before the ChallengerProposer schema rejection. The five responses reconciled to 7,249 tokens and USD 0 on the router ledger.

- Recorded Windows and Edge verification, one authorized 9Router acceptance attempt, and broker reconciliation against the router ledger. Live acceptance stopped on the ChallengerProposer transport timeout.
- Added a configurable Gateway timeout capped by the Orchestrator deadline, late-response accounting, and a verified Windows timezone dependency. Corrected future-dated BLS test fixtures and hardened Windows worker progress publication.
- Recorded the authorized post-repair 9Router run. The broker reconciled 1,606 tokens at zero recorded cost before Council stopped on an invalid MacroAnalyst response.

## Unreleased — Phase 02B (2026-12-07)
- Extend gated raw receipt capture, Decimal normalization, quality/recovery, candidate WebSocket protocol and immutable checkpoint.
- Add fixture-only partitioned Parquet/DuckDB manifest store, CCXT-shaped comparison, tests and dependency review.
- No real market acquisition, production dependency approval, trading, strategy, or Phase 03. CI evidence and limitations recorded separately.

## 0.1.0 — 2026-12-07
- Introduced v5 specification freeze and v4 scope migration notes.
- Added strict paper-only configuration, offline CLI, UTC Decimal MarketBar contract, stable content hash, synthetic fixtures and single-stream replay with failure detection.
- Added tests, local evidence, CI definition, research register and security/risk/data specifications.
- No live data ingestion, execution, AI model, dashboard or deployment included.

## Unreleased — Phase 02C
- Fix YAML plain scalar parsing, hash-pin candidate wheels, require complete current REST checkpoint before subscribing or resubscribing. Disable real streaming explicitly pending audit. Preserve paper scope.


02E owner amendment (2026-12-07): Binance Vision BTC/USDT spot hourly is the selected historical research candidate; no IDR conversion or equivalence. Indodax inactive; live WebSocket, CCXT, NautilusTrader formally deferred and not G02 prerequisites. G02-A requires engineering, regression and security evidence; G02-B requires permitted real data, verified semantics, manifests and replay. Neither gate is approved merely by this amendment. See ADR 0005 and 02E report. No live execution, paid service, private credentials or Phase 03.


02F (2026-12-07): historical monthly resume journal, fixture archive-to-Parquet/restart tests, OSV package scan and CycloneDX candidate inventory added. OSV job 146506497703 returned zero findings for DuckDB 1.4.4 and websockets 16.0; PyPI digest matches verified for Linux CPython 3.13 wheels. No native binary or attestation clearance. Real acquisition remains gated on owner terms/eligibility and independent security approval; do not use hosted runners to circumvent restrictions. No Phase 03. See 02F report for exact evidence.


02G (2026-12-07): security review fixes verified at aa80350222052fa59835bcd6bb2eb205d1680de1, CI 47784450332: 8/8 regression matrix and security job success; all nine pinned wheel digests, license metadata and publisher attestations verified, OSV zero findings for two packages. Proposed narrowly scoped adoption remains pending independent management approval. Owner terms/access eligibility not confirmed; no real acquisition. G02-A technical evidence complete for limited scope, approval pending; G02-B blocked. See 02G report.

02H management decision (2026-12-07): G02-A PASS for restricted historical research only. ADR 0006 APPROVED by the management decision supplied in Mission 02H: exact verified DuckDB 1.4.4 artifacts, isolated private noncommercial paper-only research, local private storage, extension autoload/autoinstall disabled, no secrets. Websockets 16.0 remains legacy fixture-only. Residual native-binary and supply-chain risks remain; no formal certification or production approval. G02-B BLOCKED: no genuine owner terms acceptance or eligible execution environment confirmed, zero real candles; acquisition not attempted. Owner authorization is separate. G02 remains blocked, no merge or Phase 03. See 02H report. This decision supersedes earlier pending-adoption status, without rewriting historical reports.

## Unreleased — V6.1 Mission 02

- Tambahkan pengamatan struktur pasar dari bar tertutup dan arsip bukti SQLite untuk replay fixture XAU/USD.
- Catat sumber upstream, lisensi, SBOM dan hasil uji kandidat Nautilus V2 RC10 yang terisolasi.

## Unreleased — V6.1 Mission 03

- Evaluate NautilusTrader RC10 with isolated XAU/USD fixture parity, causal S2 and order-block events.
- Reconcile a durable SQLite fill ledger on restart and export a static Lightweight Charts inspection view.
- Validate authorized local XAU/USD session files with explicit source and rights metadata.

## Unreleased — V6.1 Mission 04

- Connect verified local XAU/USD sessions to RC10 research with configurable assumptions, chronological splits and scenario metrics.
- Execute offline Chronos-Bolt Tiny against a last-close baseline using a separate prediction journal.
- Add dashboard strategy selection, comparison, structure, equity, drawdown, rejections and prediction inspection.

## Unreleased — V6.1 Mission 08

- Add deterministic episodic & semantic learning memory (`azworxquant/v6/learning.py`) outside the repository boundary with idempotent experiment ingestion, Museum of Failures repeat-blocking, and evidence-linked Markdown export.
- Mission 08B hardening: repair pure-stdlib CI, add hash-pinned `requirements-v6-intelligence.txt` (`networkx==3.7`, `psutil==7.2.2`) and CI `intelligence` job, enforce cryptographic episode/registry integrity, persist 7-role council runs with prior memory retrieval, extend dashboard UI & CLI (`--memory`), benchmark KG vs SQLite, and document local LLM blocker.

## Unreleased — V6.1 Mission 09

- Add unified executable research runtime (`azworxquant/v6/runtime.py` with `--demo` CLI), cryptographic digest verification for `council_runs` and `lessons`, self-retrieval prevention, operator readiness display in `dashboard.py`, and enforced browser/intelligence tests (`tests/test_v6_mission09.py`).
- Mission 09B completion: align Python 3.13 / Pyrefly config (`.python-version`, `pyproject.toml`), add hash-pinned `requirements-v6-browser.txt` and mandatory `browser-verification` CI job with real Lightweight Charts 5.3.0 bundle, replace demo metrics with fixture-backed `build_fixture_ledger`, require dev-only `observation_id` across 2 distinct `S2` cycles, and record exact `Qwen/Qwen2.5-0.5B-Instruct-GGUF` provenance.

## Unreleased — V6.1 Mission 10

- Add provider-neutral `UniversalAIProvider` (`azworxquant/v6/ai_provider.py`, `configs/ai_provider.example.json`) with 9Router/OpenRouter/OpenAI-compatible support, non-loopback & redirect guards, credential redaction, and controlled mock HTTP tests.
- Enforce non-overlapping dev/holdout windows, causal structure filtering, and source-based `code_sha256` in `azworxquant/v6/runtime.py`.
- Add multi-market foundation (`azworxquant/v6/markets.py`) for Forex/Metals (`XAU/USD`, `EUR/USD`, `GBP/USD`), read-only CCXT crypto mapping, and synthetic Solana memecoin risk/provenance contracts, plus `#operator` panel in `dashboard.py`.
- Mission 10B hardening: resolve Pyrefly diagnostics, enforce fail-closed `paid_usage_permitted` / `allowed_models` / `max_total_tokens` / `max_response_bytes` / HTTPS remote & URL-credential checks, connect `UniversalAIProvider` to `runtime.py` CLI (`--provider-config`, `--test-connection`, `--discover-models`), consolidate engine reference path, verify candle `available_at`, and harden CCXT `precisionMode` & complete Solana mint validation.

## Unreleased — V6.1 Mission 11

- Enforce explicit approved synthetic provenance (`APPROVED_SYNTHETIC_FIXTURE_HASHES`), conservative pre-request token reservation, holdout-metric stripping from all council providers, and `cited_episode_ids` validation.
- Add explicit `--engine` (`auto`, `nautilus`, `stdlib-reference`) mode, `execution_mode` display in `dashboard.py`, and reproducible Windows PowerShell launcher (`tools/launch_operator.ps1`).

## Unreleased — V6.1 Mission 12

- Verify live 9Router `/v1/models` discovery (86 models: 15 `*-free`, 71 paid/unknown) without executing unauthorized inference.
- Harden pre-request token reservation (including timeouts), UTF-8 byte-length token upper bound, immutable `authorized_synthetic_only`, private memory ID stripping, provider/model-bound council cache, and nonzero exit status on failed connection checks.

## Unreleased — V6.1 Mission 13

- Reject unapproved fixture hashes before simulation in `build_fixture_ledger`, remove `prior_regimes` from `sanitize_context`, bind council cache to endpoint/auth settings, track `tokens_reserved` vs `tokens_reported` + `returned_model`/`latency_ms`, and add `tools/recover_histdata.py` SHA-256 verifier.

## Unreleased — V6.1 Mission 14

- Add bounded asynchronous 7-role council (`run_async_research_council` in `azworxquant/v6/learning.py`) with per-role latency and `tracemalloc` telemetry, per-role AI opinion table `#learning-council-roles` in `dashboard.py`, and interactive session runner `tools/run_mission14_council.py`.

## Unreleased — V6.1 Mission 15

- Registry provider v2, adapter OpenAI-compatible dan System One Choice, rute per peran, reservasi session/provider dan izin biaya runtime.
- Demo council mock tanpa jaringan, validasi konfigurasi CLI, tabel AI Gateway di dashboard, dan regresi browser.
- Validasi hasil forecast numerik sebelum penyegelan jurnal.

## Unreleased — V6.1 Mission 15B

- Menambah alias ID model per profil, isolasi key bersama pada origin yang sama, anggaran subscription lintas profil, dan pembacaan meter OpenCode Go.
- Mengembalikan bukti development sintetis khusus peran dengan field numerik terbatas.
- Menambah launcher smoke lokal satu percobaan, metadata hasil dan regresi keamanan.

## Unreleased — V6.1 Mission 16

- Menambah benchmark forecasting kausal, baseline last-close dan moving-average, kandidat Chronos lokal dan adapter numerik HTTPS dengan provenance dan budget Gateway v2.
- Menyegel hasil per origin dan menilai model pada populasi yang cocok.
- Menambah Forecasting Lab di dashboard, bukti development untuk PredictionAnalyst, launcher offline dan smoke remote satu percobaan.

## Unreleased — V6.1 Mission 17

- Menambah proyeksi tick fixed-point, Parquet sintetis content-addressed, agregasi Polars dan sidecar DuckDB dengan query terbatas.
- Memeriksa paritas dengan candle dan replay referensi serta menyediakan jembatan ke jurnal prediksi offline.
- Menambah benchmark empat ukuran dan dashboard Data Engine Lab dengan bukti browser.

## Unreleased — V6.1 Mission 18

- Menambah Research Terminal FastAPI loopback dan UI sembilan halaman dengan chart lokal.
- Menambah job sintetis bounded, deduplikasi, log status SQLite dan pemulihan restart.
- Menambah inspeksi read-only untuk bukti, profil provider dan gate, serta launcher Linux dan Windows.

## V6.1 Mission 19 — Macro Intelligence

- Tambahkan registry 16 seri, ledger release/vintage yang atomik, dan kueri UTC as-of.
- Tambahkan halaman Macro Intelligence, grafik inflasi/yield lokal, dan bukti sintetis development untuk MacroAnalyst.
- Tambahkan adapter ekspor FRED lokal, profil provider dengan kuota request nol, serta review OpenBB dan hak data.

## V6.1 Mission 20 — Strategy Research Lab

- Tambahkan strategi S3 mean reversion, registry fitur dan perbandingan walk-forward dengan S0/S1/S2.
- Tambahkan profil eksekusi referensi dengan spread, fee, latency, gap, adverse movement dan kill switch yang terukur.
- Tambahkan batch SQLite, review Council development, validasi proposal mock dan halaman Terminal ke-11.
- Siapkan workflow CI manual self-hosted untuk Windows dan Ubuntu x64, dengan panduan isolasi dan runner sementara.

## V6.1 Mission 21 — Research Orchestrator

- Menambahkan alur riset sintetis multi-siklus dengan konfigurasi bertipe, pemeriksaan provenance, proposal berparameter, evaluasi dan pengalaman riset terverifikasi.
- Menghubungkan Council deterministik atau mock, Strategy Lab, Experiment Registry dan episodic memory melalui checkpoint SQLite.
- Menambahkan halaman Terminal terautentikasi, riwayat, pembatalan, recovery atas perintah operator dan demonstrasi offline yang dapat dijalankan ulang.

## V6.1 Mission 22 — Evidence fusion and verified cross-session memory

- Mengikat observasi sintetis, jadwal macro, statistik dan artefak Chronos-Bolt pada identitas bukti dan cutoff yang sama.
- Menambahkan Council mock berprofil Gateway v2 dan validasi proposal yang dapat memilih kandidat S3 yang diizinkan.
- Menggunakan kembali trial development yang terverifikasi lintas sesi dan menampilkan asalnya di Terminal.

### V6.1 Mission 22B

- Authorized external research supports a bounded 120-second session and a 25-second timeout for automatically configured loopback gateways. Offline session limits remain at 30 seconds.
- The Orchestrator keeps Start disabled until the admission state, saved history, and submit handler have loaded.
- Terminal remembers the gateway URL and route in the local workspace. The API key stays in process memory.
- Provider Settings validates explicit routes against model discovery and reports connection failures. Council output reservations fit the seven-request, 16,384-token synthetic acceptance profile.
- Local gateway combos can declare approved upstream response IDs. The Council records the returned model and rejects IDs outside the profile.
- The Windows regression verifies all seven loopback responses, proposal validation, one experiment, and history after restart.
- Fixed authenticated Terminal Council calls through the supervisor broker. Added durable input-plus-output budget reservations, subscription checks and duplicate-request protection.
- Verified accepted and rejected proposals and authentication errors against a controlled loopback provider. Trace and proposal provenance identify simulated responses as mock.

## V6.1 Mission 23 — Public BLS macro evidence

- Menambahkan akuisisi CPI BLS dan jadwal rilis melalui CLI terbatas dengan capture SQLite tersegel.
- Menambahkan snapshot CPI deskriptif dan kalender UTC/Asia/Jakarta ke Terminal Macro Intelligence.
- Mempertahankan cutoff akuisisi, riwayat revisi dan isolasi dari bukti sintetis serta inferensi eksternal.

## V6.1 Mission 24 — Economic events and release vintage evidence

- Menambahkan capture workbook revisi CPI BLS yang dipin dan pencocokan persis terhadap snapshot API.
- Menambahkan kalender, filter state dan provenance, serta chart window event sintetis pada Terminal.
- Menambahkan konteks event kausal ke MacroAnalyst deterministik dan mock.

## V6.1 Mission 25 — Market capture ledger and prospective CPI

- Menambahkan indeks candle dan receipt BTC/USDT di SQLite serta tampilan Market Data terautentikasi.
- Memakai kembali normalisasi dan gate koleksi Binance Vision tanpa mengubah admisi historis.
- Menambahkan CLI polling CPI prospektif dengan baseline, cooldown, batas request dan waktu pertama teramati.

## V6.1 Mission 26 — Quantitative benchmark and readiness

- Menambahkan proyeksi perbandingan strategi walk-forward pada batch yang sudah disegel.
- Menambahkan perbandingan forecast matched-origin dan chart forecast terhadap aktual pada Forecasting Lab.
- Menambahkan backup SQLite capture CPI untuk transfer baseline dan reservasi.
