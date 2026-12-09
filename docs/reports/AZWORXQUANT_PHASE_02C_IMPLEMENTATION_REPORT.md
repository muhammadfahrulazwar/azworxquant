# AZWORXQUANT — Laporan Implementasi Phase 02C

Tanggal: 7 Desember 2026. PRD v5.0. **Putusan: NOT READY; G02 belum lulus.**

## 1. Ringkasan eksekutif
Perbaikan startup CI berhasil; kedua matriks berjalan pada Ubuntu dan Windows, Python 3.12/3.13. Instalasi kandidat dengan hash pin, pengujian Parquet dan verifikasi manifest lulus dalam fixture CI. Recovery stream sekarang membutuhkan checkpoint REST lengkap sebelum ACK. Tidak ada data pasar nyata yang diperoleh dan tidak ada integrasi perdagangan. Audit keamanan, hak data dan semantik sumber masih memblokir G02.

## 2. Identitas commit dan PR
- Baseline audit: [b09ca826308f825f5ee8f2c9e5512d66942b9fb8](https://github.com/muhammadfahrulazwar/azworxquant/commit/b09ca826308f825f5ee8f2c9e5512d66942b9fb8).
- Perbaikan CI: [f6a93735328f7c702c5eda4226fd33c25b82c659](https://github.com/muhammadfahrulazwar/azworxquant/commit/f6a93735328f7c702c5eda4226fd33c25b82c659).
- Implementasi yang diuji: [c7f6bf1ae80e08841e1ae692bc21e56eea8dfb53](https://github.com/muhammadfahrulazwar/azworxquant/commit/c7f6bf1ae80e08841e1ae692bc21e56eea8dfb53).
- [Branch](https://github.com/muhammadfahrulazwar/azworxquant/tree/feature/phase-02-market-data); [PR #1](https://github.com/muhammadfahrulazwar/azworxquant/pull/1), target develop, draft, tidak merge. Commit laporan sesudah implementasi hanya menambahkan dokumen; bukan SHA yang diuji.

## 3. Akar masalah CI
Run [47777554309](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47777554309) gagal, daftar jobs kosong. Check-suite endpoint ditolak connector (INVALID_ARGUMENT, endpoint not allowed); commit check-runs kosong. Anotasi asli tidak dapat diperoleh. Namun penyebab konkret direproduksi dengan PyYAML lokal: plain scalar pada run: python -m pip install --only-binary=:all: --no-deps ... mengandung kolon-spasi dan menghasilkan ScannerError: mapping values are not allowed here. Folded scalar run: >- menghilangkan kesalahan parse. Bukti kausal tambahan: setelah perubahan, run 47778659927 menghasilkan 8 job sukses. Tidak ada bukti instalasi menjadi penyebab kegagalan lama.

## 4. Perubahan implementasi
- .github/workflows/ci.yml: perbaikan scalar YAML, fail-fast false pada kedua matrix, instalasi --require-hashes, pip check dan metadata.
- requirements-phase02-candidate.txt: pin SHA-256 wheel kandidat CPython 3.12/3.13 Linux x86-64 dan Windows AMD64; tidak mengubah versi.
- azworxquant/market_data/stream.py: checkpoint restore, rekonsiliasi lengkap, cutoff UTC, pemeriksaan origin/receipt, overlap batas sebelumnya; permit satu kali sebelum ACK; invalidasi pada disconnect; live transport dinonaktifkan eksplisit.
- tests/test_market_data.py: pertahankan assertion lama, tambah prasyarat recovery pada tes stream serta penolakan checkpoint stale/incomplete.
- DATA_SPEC.md, PROJECT_STATE.md, TASKS.md, MASTER_PLAN.md, CHANGELOG.md, TEST_PLAN.md, docs/adr/0004-market-data.md, docs/licenses/phase02.md: perubahan kebijakan dan evidence gate.
- Ditambah sesudah commit implementasi: laporan ini. Tidak ada file dihapus pada 02C.

## 5. Pengujian lokal
Python 3.13.5; reproduksi YAML ScannerError dan parsing scalar yang diperbaiki berhasil. DNS github.com, pypi.org, files.pythonhosted.org gagal dengan gaierror [Errno -3] Temporary failure in name resolution. DuckDB, pip-audit, CCXT, NautilusTrader tidak ditemukan; websockets dan PyYAML ditemukan. Suite Python repository tidak dijalankan lokal dalam misi ini; jangan menyamakan hasil CI dengan lokal. Tidak ada angka local regression baru.

## 6. Pengujian remote
Run perbaikan [47778659927](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47778659927): 8/8 jobs sukses. Setiap offline 43 tes total, 41 lulus, 2 skip (DuckDB dan websockets tidak terpasang); setiap candidate 43 lulus, 0 skip. Instalasi duckdb-1.4.4 dan websockets-16.0 serta pip check sukses.

Run implementasi [47778785683](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47778785683): delapan job completed/success, log masing-masing diperiksa:

| OS/Python | Offline job | Hasil | Candidate job | Hasil |
|---|---:|---|---:|---|
| Ubuntu 3.12 | 146492399142 | 43 lulus, 2 skip | 146492399561 | 45 lulus |
| Ubuntu 3.13 | 146492399515 | 43 lulus, 2 skip | 146492399529 | 45 lulus |
| Windows 3.12 | 146492399543 | 43 lulus, 2 skip | 146492399478 | 45 lulus |
| Windows 3.13 | 146492399528 | 43 lulus, 2 skip | 146492399514 | 45 lulus |

Total 360 eksekusi tes: 352 lulus, 8 skip, 0 gagal. Skip offline sengaja karena DuckDB dan websockets tidak dipasang; candidate matrix menggunakan AQ_REQUIRE_CANDIDATES=1, 0 skip. Semua candidate memasang dua versi tepat dan pip check menyatakan No broken requirements found. Tes dataset mencakup pembuatan Parquet, manifest, pembukaan ulang store, query rentang, presisi dan korupsi Parquet. Tes checkpoint/replay dan penolakan stale/incomplete lulus. Ini bukti fixture, bukan venue nyata. Tidak mengklaim pengujian PR merge-ref terpisah atau report-only commit.

## 7. Dependency dan keamanan
DuckDB 1.4.4 (MIT), websockets 16.0 (BSD-3-Clause). Hash allowlist berada di [requirements-phase02-candidate.txt](https://github.com/muhammadfahrulazwar/azworxquant/blob/c7f6bf1ae80e08841e1ae692bc21e56eea8dfb53/requirements-phase02-candidate.txt); sumber metadata [DuckDB PyPI](https://pypi.org/project/duckdb/1.4.4/) dan [websockets PyPI](https://pypi.org/project/websockets/16.0/). Instalasi hash-pinned berhasil di empat kombinasi OS/Python. Provenance berupa metadata distribusi dan integritas hash; verifikasi kriptografis attestations, review native source, SBOM dan vulnerability scan belum dilakukan. pip check bukan vulnerability scan. Polars tidak dibutuhkan untuk fixture ini. CCXT comparison helper yang ada diuji dengan data sintetis, bukan adapter CCXT aktual; bukan sumber independen dari Indodax. NautilusTrader belum diinstal/import; assessment metadata sebelumnya tidak membuktikan compatibility. Tidak ada klaim bahwa kandidat bebas CVE.

## 8. Data pasar dan otorisasi
0 candle asli, 0 request venue, tidak ada coverage tanggal nyata atau raw hash nyata. Semua fixture berlabel sintetis. [REST resmi](https://github.com/btcid/indodax-official-api-docs/blob/master/Public-RestAPI.md) dan [WebSocket resmi](https://github.com/btcid/indodax-official-api-docs/blob/master/Marketdata-websocket.md) menjadi referensi, bukan bukti live. [Syarat umum Indodax](https://help.indodax.com/hc/id/articles/4416650994585-SYARAT-DAN-KETENTUAN-UMUM) menjadi batas kehati-hatian; izin tertulis belum tersedia. Jangan menyamakan akses publik dengan izin archival.
Rancangan lima tahap: review dokumen; izin discovery tertulis terpisah (maksimum satu request satu jam tertutup, tanpa retry, tanpa menyimpan payload kecuali diizinkan); verifikasi semantik timestamp/volume/batas; izin collection/archive; admission melalui SourceApproval dan rekonsiliasi lengkap. Discovery belum diimplementasikan sebagai jalur jaringan dan belum diotorisasi. Dengan ini circular dependency diidentifikasi dan desain dipisahkan, tetapi belum tuntas secara runtime. Alternatif seperti Tokocrypto dan Pintu perlu pemeriksaan tertulis hak data dan keberadaan pair BTC/IDR, coverage 1h serta akses gratis; belum dinyatakan legal atau kompatibel. Tidak mengganti venue. Token publik, heartbeat, epoch dan offset nyata masih belum terverifikasi; live WebSocket diblokir eksplisit.

## 9. Status task
AQ-101–106: selesai pada baseline Phase 01, regression tetap tercakup. AQ-107: partial, repository private dan history terverifikasi, hardware OS dan lisensi proyek owner belum diketahui. AQ-108: CI matrix PASS; dependency adoption masih BLOCKED. AQ-201: BLOCKED hak dan semantik. AQ-202: fixture PASS, real adapter BLOCKED. AQ-203: fixture Parquet/DuckDB PASS; audit dependency BLOCKED. AQ-204: recovery in-process fixture PASS; live dan durable continuity BLOCKED. AQ-205: manifest/replay fixture PASS; data asli BLOCKED. AQ-206: BLOCKED, CCXT aktual dan NautilusTrader spike belum dilakukan. AQ-301 dan selanjutnya tidak dimulai.

## 10. Acceptance
| Kriteria | Status |
|---|---|
| CI startup dan dua matrix | PASS |
| Regression dan kandidat lintas platform | PASS |
| Hash-pinned wheel installation dan pip check | PASS |
| Fixture Parquet/manifest/replay | PASS |
| Fixture stale/incomplete checkpoint dan ACK bypass | PASS |
| Recovery durable lintas proses, overlap pembandingan konten lama, expiry permit saat ACK, heartbeat nyata | BLOCKED |
| Vulnerability scan/attestation dan adopsi | BLOCKED |
| Real source rights, timestamp, volume, coverage | BLOCKED |
| Discovery runtime terpisah | FAIL |
| Perbandingan alternatif dengan hak data terverifikasi | BLOCKED |
| CCXT aktual/NautilusTrader spike | BLOCKED |
| G02 | BLOCKED |

## 11. Defek dan keputusan engineering
Permit recovery saat ini hanya in-memory: tracker baru tidak mempertahankan watermark terdahulu; overlap saat ini menguji batas waktu, belum membandingkan konten dengan checkpoint sebelumnya secara eksplisit. Permit tidak memiliki expiry independen antara recover dan ACK. Session heartbeat protokol aplikasi belum divalidasi. capture_public memuat kode kandidat setelah unconditional gate sehingga tidak dapat dieksekusi; jangan menyebutnya operational. Keputusan tanpa arahan detail owner: gunakan folded scalar, wheel allowlist, fail-fast false, permit satu kali dan cutoff UTC; pertahankan pin yang sudah ada dan tunda Polars; tetap draft. Tidak mengubah scope, lisensi owner atau data rights.

## 12. Langkah reproduksibel berikutnya
1. Jalankan python -m unittest discover -s tests -v pada checkout SHA implementasi; instal kandidat dalam venv terisolasi dengan python -m pip install --only-binary=:all: --no-deps --require-hashes -r requirements-phase02-candidate.txt. Set AQ_REQUIRE_CANDIDATES=1 (PowerShell: $env:AQ_REQUIRE_CANDIDATES='1'); ulangi suite.
2. Dalam lingkungan berizin akses registry/OSV, verifikasi attestation wheel dan jalankan pip-audit terhadap dua pin; catat versi scanner, database, hasil dan tanggal. Jangan mengaktifkan runtime jika gagal.
3. Persist watermark/checkpoint recovery dan bandingkan overlap economic event_id; uji restart tracker, ACK terlambat, race clock, heartbeat serta kegagalan storage. Jangan menganggap REST merekonstruksi ticks.
4. Dapatkan izin tertulis Indodax untuk discovery dan archival secara terpisah. Baru implementasikan bounded probe yang tidak memiliki jalur admission; verifikasi semantik dan rekam provenance sesuai izin.
5. Evaluasi alternatif tanpa pindah scope, jalankan CCXT aktual pada data yang diizinkan dan NautilusTrader stable import spike terisolasi setelah review dependency.
6. Ajukan independent audit hanya setelah blocker terselesaikan. Jangan merge, deploy, trading nyata atau memulai Phase 03.

**Verdict akhir: NOT READY.** Perbaikan CI dan fixture storage telah dibuktikan; penerimaan G02 belum terpenuhi.
