# AZWORXQUANT — Laporan Implementasi Phase 02F

Tanggal: 7 Desember 2026. Putusan akhir: **NOT READY**.

## Ringkasan
Pipeline historis fixture BTC/USDT berhasil diuji end-to-end hingga Parquet dan manifest; recovery bulanan, crash sebelum commit dan concurrent acquisition telah diuji. Seluruh delapan job regresi dan satu job keamanan berhasil. Data nyata belum diambil karena kelayakan akses owner dan lingkungan belum terbukti; tidak ada bypass geografis.

## Commit dan lingkungan
Baseline report 66b752a6e4d3fe846e3f5372c70a1db11ef91891; implementasi 02F [99e4c60a34a0a9cb9676e9d3fdae7a9b9758f4ef](https://github.com/muhammadfahrulazwar/azworxquant/commit/99e4c60a34a0a9cb9676e9d3fdae7a9b9758f4ef). Dokumentasi dan SBOM c9dbc6540dc2a67dcc92946b505abab49a1b28de; register 51bce5d3eec2086becb2822fbcd85f8199f6b503. Commit laporan tersendiri tidak mengubah kode. GitHub connector digunakan; tidak mengulangi percobaan DNS container yang gagal pada 02E. Tidak ada local regression baru. GitHub-hosted Ubuntu dan Windows, CPython 3.12/3.13, dipakai untuk fixture; Ubuntu 3.13 untuk security scan. Runner bukan bukti lokasi/kelayakan untuk Binance.

## Data rights dan akses
[Terms dataset resmi](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md) diperiksa ulang, blob d47bf55acfd83456d6fe57b31f400b42bda83c19 tetap sama; versi 1.0, 26 Agustus 2026. Lisensi CC BY-NC-SA 4.0 untuk riset historis pribadi nonkomersial, tunduk ketentuan tambahan. Klausul 1.4 menyatakan akses atau upaya akses dianggap persetujuan. [Ketentuan umum](https://www.binance.com/en/about-legal/terms) dan daftar wilayah terlarang belum dapat diverifikasi secara memadai untuk owner maupun runner. Tidak menyatakan Indonesia terlarang atau diizinkan secara pasti. Owner harus membaca ketentuan umum/dataset, memastikan kelayakan dirinya dan lokasi mesin, menerima sendiri jika setuju, serta merekam review. Tidak menerima ketentuan atas namanya. Tidak menghubungi Indodax. Tidak menggunakan proxy/VPN/runner untuk bypass.
Guardrail baru AQ_ARCHIVE_ACCESS_REVIEW harus sama dengan blob terms setelah review nyata; AQ_ARCHIVE_SECURITY_REVIEW=approved hanya setelah audit independen. Guardrail bukan bukti legal otomatis. Proxy environment dinonaktifkan pada downloader.

## Akuisisi dan provenance
0 candle pasar nyata; 0 ZIP resmi diunduh; coverage nyata kosong; checksum resmi dan manifest/replay hash nyata belum tersedia. Target 2025 adalah 8.760 interval, bukan hasil. Tidak ada data mentah di GitHub, artifact, atau layanan lain. CLI mendukung smoke test --month 1 dan resume setahun; root nyata wajib di luar checkout. Fixture Februari 2025 berisi 672 candle sintetis; validasi mikrodetik, closed interval, BTC base volume dan USDT quote berdasarkan schema dokumentasi, bukan konfirmasi payload live. Repeated acquisition fixture dengan receipt berbeda menghasilkan event_id ekonomi identik; replay hash receipt berbeda secara sengaja; dedup mempertahankan receipt pertama.

## Implementasi dan recovery
ArchiveJournal SQLite BEGIN IMMEDIATE, synchronous FULL, primary key origin/month, validasi penuh sebelum commit, reuse receipt terverifikasi, serialisasi concurrent writers. Crash sebelum commit menyebabkan raw orphan tidak diadmit otomatis; resume mengunduh lagi. Interrupted download tidak mencatat checkpoint. Interrupted manifest publication tidak mengadmit Parquet orphan; rebuild berhasil. CLI menggunakan pemeriksaan eksplisit menggantikan assert runtime. Tidak mengubah streaming deferred. Batasan: checkpoint yang sudah committed tidak otomatis polling revisi vendor; untuk revisi gunakan root baru dan audit perbandingan. SQLite local filesystem, bukan distributed lock; belum menguji power loss fisik. Guardrail security memakai approval operator, bukan signature. Fixture tidak membuktikan ZIP resmi atau durabilitas perangkat owner.

## Security dan SBOM
Job [146506497703](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47783073693/job/146506497703) sukses. Scanner direct-osv-audit/1 menggunakan https://api.osv.dev/v1/query pada 2026-12-07T08:44:03.583241Z. DuckDB 1.4.4: 0 temuan OSV; websockets 16.0: 0 temuan OSV. Wheel Linux CPython 3.13 dicocokkan dengan allowlist SHA256 dan PyPI release JSON:
- DuckDB MIT, classifier MIT; hash 7df7351328ffb812a4a289732f500d621e7de9942a3a2c9b6d4afcf4c0e72526.
- websockets BSD-3-Clause, License-Expression cocok; hash 95724e638f0f9c350bb1c2b0a7ad0e83d9cc0c9259f3ea94e40d7b02a2179ae5.
SBOM CycloneDX 1.5 dua kandidat disimpan di docs/licenses/phase02-sbom.json, berdasarkan output aktual CI pukul 08:44:03.582911Z. Ini inventory package, bukan SBOM native lengkap; tidak memverifikasi attestations, embedded dependencies atau semua wheel melalui API metadata. Hash-pinned candidate install tetap berlaku pada empat platform. Tidak ada dependency runtime baru. Websocket hanya regresi legacy; jalur historis tidak mengimpornya. OSV zero findings bukan jaminan bebas kerentanan. Independent adoption approval belum diberikan; pip check bukan scan.

## CI dan tes
[Run 47783073693](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47783073693) pada commit implementasi: 9/9 job completed success (8 matrix + 1 security). 68 tes unik, 544 eksekusi, 532 lulus, 12 skip, 0 gagal. Offline setiap job 65 lulus + 3 skip (dua tes DuckDB, satu websockets); kandidat setiap job 68 lulus tanpa skip.
| Platform | Offline job | Candidate job |
|---|---:|---:|
| Ubuntu 3.12 | 146506498044 | 146506498137 |
| Ubuntu 3.13 | 146506497989 | 146506498101 |
| Windows 3.12 | 146506498052 | 146506498136 |
| Windows 3.13 | 146506498001 | 146506498002 |

Tujuh tes baru lulus di candidate: resume tanpa download, concurrency single download, interrupted download, abrupt subprocess exit 17 sebelum commit, corruption checkpoint, economic identity, archive-to-Parquet dengan interrupted manifest/restart/query. Log tiap matrix diperiksa. Tidak ada klaim local suite atau PR merge-ref checks. Baseline 61 tes dipertahankan.

## File
Modifikasi providers.py, archive_run.py, dataset.py dalam azworxquant/market_data; .github/workflows/ci.yml. Baru archive_resume.py, tests/test_archive_resume.py, tools/audit_dependencies.py. Dokumentasi PROJECT_STATE.md, TASKS.md, CHANGELOG.md, TEST_PLAN.md, DATA_SPEC.md, MASTER_PLAN.md, SECURITY.md, RESEARCH_DATABASE.md, docs/licenses/phase02.md, docs/research/candidates.json; SBOM baru docs/licenses/phase02-sbom.json. Tidak ada file dihapus.

## Gate
| Kriteria | Status |
|---|---|
| G02-A fixture E2E dan recovery | PASS |
| G02-A 8 matrix | PASS |
| OSV scan, hash, package SBOM | PASS |
| Security adoption/attestations/native review | BLOCKED |
| G02-A keseluruhan | BLOCKED |
| G02-B hak dataset bersyarat | PASS pada dokumen saja |
| Kelayakan owner dan mesin | BLOCKED |
| Candle nyata, checksum, manifest, replay, durable availability | BLOCKED |
| G02-B keseluruhan | BLOCKED |

AQ-202/203/204/205 fixture maju dan lulus; real evidence masih terbuka. AQ-108 security package scan selesai, adoption belum. AQ-107 owner hardware/license tetap belum diketahui. AQ-201 eligibility belum lengkap. AQ-206 tetap deferred. Tidak membuka Phase 03.

## Keputusan dan tindakan yang dibutuhkan
SQLite per-root journal, lock selama download, orphan tidak diadmit, OSV direct query tanpa dependency scanner tambahan, SBOM package minimal. Tidak otomatis menjalankan akuisisi dari hosted runner. Owner perlu memeriksa dan menerima terms sendiri, memastikan akses mesin yang sah dan memperoleh approval security independen; setelah itu gunakan mesin tersebut dengan AQ_MODE=paper, AQ_ARCHIVE_PURPOSE=private-noncommercial-historical-research, AQ_ARCHIVE_ACCESS_REVIEW=<blob terms yang benar-benar direview>, AQ_ARCHIVE_SECURITY_REVIEW=approved hanya jika benar. Instal hash-pinned candidate dan jalankan python -m azworxquant.market_data.archive_run --year 2025 --month 1 --root <folder privat di luar repo>, kemudian ulangi tanpa --month apabila smoke test berhasil. Hentikan bila akses ditolak. Simpan data privat, jangan upload. Ajukan audit independen dengan actual manifest dan hasilnya.
[Branch](https://github.com/muhammadfahrulazwar/azworxquant/tree/feature/phase-02-market-data) · [Draft PR #1](https://github.com/muhammadfahrulazwar/azworxquant/pull/1). Tidak merge/deploy/trading. **NOT READY.**
