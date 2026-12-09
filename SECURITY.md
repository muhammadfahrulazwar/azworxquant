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


02G (2026-12-07): security review fixes verified at aa80350222052fa59835bcd6bb2eb205d1680de1, CI 47784450332: 8/8 regression matrix and security job success; all nine pinned wheel digests, license metadata and publisher attestations verified, OSV zero findings for two packages. Proposed narrowly scoped adoption remains pending independent management approval. Owner terms/access eligibility not confirmed; no real acquisition. G02-A technical evidence complete for limited scope, approval pending; G02-B blocked. See 02G report.

02H management decision (2026-12-07): G02-A PASS for restricted historical research only. ADR 0006 APPROVED by the management decision supplied in Mission 02H: exact verified DuckDB 1.4.4 artifacts, isolated private noncommercial paper-only research, local private storage, extension autoload/autoinstall disabled, no secrets. Websockets 16.0 remains legacy fixture-only. Residual native-binary and supply-chain risks remain; no formal certification or production approval. G02-B BLOCKED: no genuine owner terms acceptance or eligible execution environment confirmed, zero real candles; acquisition not attempted. Owner authorization is separate. G02 remains blocked, no merge or Phase 03. See 02H report. This decision supersedes earlier pending-adoption status, without rewriting historical reports.

## V6.1 Mission 15 — batas AI Gateway

AI Gateway v2 memakai konfigurasi lokal tervalidasi dan referensi variabel lingkungan. Transport HTTPS memeriksa origin dan tujuan IP publik, menonaktifkan redirect dan menggunakan koneksi langsung. HTTP tersedia untuk loopback eksplisit. Data keluar dibatasi pada jumlah agregat dari observasi development sintetis yang disetujui. Kredensial, isi memori, holdout dan file lokal tidak menjadi input adapter. Keputusan model hanya bisa dicatat sebagai hasil riset.

Mode budget-controlled memerlukan konfigurasi tarif batas atas dan izin runtime. Reservasi yang mungkin sudah dipakai dipertahankan setelah timeout. Penggunaan yang melebihi reservasi direkonsiliasi dan menghentikan percobaan berikutnya dalam sesi. Estimasi lokal bergantung pada kontrak biaya yang ditinjau operator dan tidak menggantikan tagihan provider. Bukti pengujian Mission 15 memakai transport mock, termasuk pengujian authorization, isolasi key, dan respons gagal. [Runbook Mission 15](docs/v6/MISSION_15_RUNBOOK.md)

### Mission 15B

Alias model dipetakan secara eksplisit dari ID request yang diizinkan ke ID respons. Kredensial bersama memerlukan trust boundary eksplisit dan origin yang sama, termasuk skema serta port efektif. Lookup kuota Go memakai path dokumentasi pada origin HTTPS yang sama dan menyimpan snapshot menurut referensi key. Anggaran subscription dikunci lintas model dan profil pada origin yang sama. Mode subscription Go memerlukan Extra Usage dimatikan oleh operator dan snapshot kuota terbaru.

Payload council hanya memakai field numerik dari observasi development sintetis yang telah diverifikasi. Data holdout, key, teks arbitrer, path dan data memori tidak menjadi bagian dari payload. Smoke lokal memerlukan izin endpoint dan biaya serta membatasi inference ke satu percobaan.

## Mission 16 — forecasting

Outbound forecasting terbatas pada window development yang identik dengan generator dan manifest sintetis hash-pinned. Adapter memakai profil HTTPS dan isolasi key Gateway v2. Sesi reserve request, token dan biaya sebelum transport. Smoke hanya mengizinkan satu attempt tanpa fallback. Epoch, input window, identitas model, mode eksekusi, serta hasil rekonsiliasi dipertahankan dalam jurnal tersegel. Holdout sintetis tetap terpisah dari inference remote dan bukti council.

## Mission 17 — sidecar analitik

Parquet baru hanya dihasilkan dari skenario sintetis. DuckDB memakai source lokal yang hash-verified, daftar path snapshot eksplisit, auto-install dan auto-load extension nonaktif, akses eksternal dimatikan dan konfigurasi dikunci. Interface query mempunyai operasi dan parameter partisi allowlisted. Artefak sintetis tidak mengubah admisi historis. [ADR V6](docs/v6/ADR-0002-synthetic-analytical-sidecar.md)

## Mission 18 — terminal loopback

Host, origin dan socket peer diperiksa pada setiap request. Token bootstrap sekali pakai ditukar dengan cookie HttpOnly dan SameSite Strict. POST memerlukan header lokal dan JSON kecil. Artefak ledger dibaca dari path server yang sudah ditetapkan, melalui filter development sintetis dan verifikasi seal. Worker tidak menerima command dari browser dan child process menjalankan hanya workflow offline. [ADR terminal](docs/v6/ADR-0003-loopback-research-terminal.md)
