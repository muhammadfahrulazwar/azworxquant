# AZWORXQUANT — Laporan Implementasi Phase 02E

Tanggal: 7 Desember 2026. Putusan: **NOT READY**. G02-A dan G02-B belum disetujui.

## 1. Ringkasan eksekutif
Pivot owner dari Indodax ke sumber historis alternatif diimplementasikan pada feature branch. Binance Vision BTC/USDT spot 1h dipilih untuk riset historis pribadi nonkomersial. Adapter Indodax tidak dihapus dan jalur network-nya diblokir. Delapan job CI implementasi lulus; dokumentasi juga dipublikasikan dan run berikutnya lulus 8/8. Belum ada akuisisi data nyata atau audit keamanan lengkap. Phase 03 tidak dimulai.

## 2. Sumber data dan hak penggunaan
Binance Vision menyediakan arsip spot bulanan/daily dan SHA-256 sidecar. Dokumen resmi [Vision Dataset Terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md) versi 1.0 tanggal 26 Agustus 2026, blob d47bf55acfd83456d6fe57b31f400b42bda83c19, menyatakan lisensi CC BY-NC-SA 4.0, dengan backtesting historis pribadi nonproduksi sebagai penggunaan yang diperbolehkan. Penggunaan komersial dan eksekusi live tidak termasuk. Atribusi/share-alike berlaku pada redistribusi yang diizinkan; jangan menyebarkan dataset mentah. Ketentuan umum dan kelayakan akses geografis tetap berlaku; tidak ada klaim izin universal. Lisensi MIT kode pengunduh bukan lisensi data.
[README resmi](https://github.com/binance/binance-public-data) blob e01e34a0b0cd91d62386a5a237190a3167138bae mendokumentasikan checksum, interval 1h dan perubahan timestamp spot ke mikrodetik mulai Januari 2025. Harga USDT, volume base BTC; USDT bukan USD/IDR. Tidak ada konversi fiktif atau pencampuran pasar.

| Kandidat | Pertimbangan | Keputusan |
|---|---|---|
| Binance Vision | Arsip bulanan gratis, checksum resmi, hak penelitian historis eksplisit bersyarat | Dipilih |
| Kraken | Arsip OHLCVT dan REST; hak retensi setara belum diverifikasi | Cadangan |
| Coinbase | REST candles, pagination terbatas; hak retensi setara belum diverifikasi | Cadangan |
| Indodax | BTC/IDR, izin belum diperoleh; owner membatalkan prioritas | Legacy nonaktif |

## 3. Arsitektur dan scope
ADR 0005 mencatat pivot. Config tetap fail-closed, paper, leverage 1, long/flat, tanpa private credentials. MarketDataProvider Protocol dengan collect_month; adapter BinanceVisionProvider menggunakan GET arsip tetap, bounded ZIP dan SHA-256. Core dispatch normalisasi berdasarkan endpoint; market identity allowlist eksplisit, UTC, Decimal, immutable raw receipts, Parquet, DuckDB, manifest dan replay tetap digunakan. Arsip sebelum 2025 menggunakan milidetik, setelahnya mikrodetik; close inclusive diubah menjadi interval exclusive. Gap, revisi, timestamp regresi, checksum dan candle belum selesai ditolak. Batas rekonsiliasi sampai 366 hari; kolektor menggunakan satu bulan per objek. Live WebSocket, CCXT, NautilusTrader ditunda secara formal; tidak wajib G02 sesuai keputusan owner. WebSocket legacy fixture tetap diuji.

## 4. Akuisisi nyata
0 candle nyata, 0 arsip nyata, tidak ada manifest atau replay hash pasar nyata. Tahun 2025 adalah target 8.760 jam, bukan hasil akuisisi. Container Python 3.13.5: DNS github.com, data.binance.vision, pypi.org gagal [Errno -3] Temporary failure in name resolution. Tidak ada download yang berhasil dan tidak ada percobaan bypass pembatasan. Program archive_run.py tersedia untuk lingkungan yang memang berhak mengakses; normal CI tidak mengunduh data pasar. Akuisisi melalui runner belum dilakukan. Kelayakan akses umum/geografis perlu diperiksa sebelum pengambilan.
Fixture baru Februari 2025: 672 jam; Februari 2024: 696 jam; keduanya sintetis. Tidak dianggap data pasar nyata.

## 5. Tes dan bukti
Baseline [47780208756](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47780208756) delapan job sukses; angka baseline yang diberikan owner 55 unik, 432 lulus dari 440 eksekusi, 8 skip.
Commit implementasi [0897a0d0768facdf7c05a6190de5c909dd337b9f](https://github.com/muhammadfahrulazwar/azworxquant/commit/0897a0d0768facdf7c05a6190de5c909dd337b9f), run [47781606592](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47781606592), log delapan job diperiksa:
| Platform | Offline job | Candidate job |
|---|---:|---:|
| Ubuntu 3.12 | 146501660367 | 146501660197 |
| Ubuntu 3.13 | 146501660214 | 146501660244 |
| Windows 3.12 | 146501660413 | 146501660217 |
| Windows 3.13 | 146501660255 | 146501659961 |
Masing-masing offline 61 total, 59 lulus, 2 skip dependency; masing-masing candidate 61 lulus, 0 skip. Total 488 eksekusi, 480 lulus, 8 skip, 0 gagal. Enam tes provider baru; baseline tetap dipertahankan. Run dokumentasi [47781814506](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47781814506) pada d73ff821b5ce96f45359de96d471232d1ab584b2: 8/8 completed success; log hitungan per tes run kedua tidak diperiksa. Tidak ada local regression suite baru; pemeriksaan lokal hanya Python, DNS, keberadaan modul. Tidak menyamakan CI dengan lokal.
Fixture Parquet/manifest/tamper/replay sebelumnya tetap berjalan; belum ada tes end-to-end khusus arsip BTC_USDT sampai Parquet atau abrupt process kill. Tidak menyatakan coverage tersebut selesai.

## 6. Dependency dan keamanan
Tidak menambah dependency. DuckDB 1.4.4 MIT dan websockets 16.0 BSD-3-Clause tetap pin/hash dari 02C; hash-verified install sebelumnya lulus. Websockets bukan dependency kritis jalur arsip, tetapi masih dipasang di candidate CI untuk regresi legacy. pip-audit dan DuckDB tidak tersedia di container, websockets tersedia. Vulnerability scan, SBOM, attestation verification dan review native binary belum selesai. pip check bukan vulnerability scan. Tidak ada klaim bebas CVE. Polars tidak dibutuhkan. Tidak ada paid services.

## 7. Task dan gate
AQ-101–106 selesai baseline. AQ-107 partial (hardware/license owner tidak diketahui). AQ-108 CI PASS, security adoption BLOCKED. AQ-201 kandidat dan terms teridentifikasi, real access/semantics BLOCKED. AQ-202 provider fixture PASS. AQ-203 storage fixture sebelumnya PASS, archive-specific end-to-end dan security masih terbuka. AQ-204 core reconciliation fixture PASS; abrupt restart dan concurrency historis belum diverifikasi. AQ-205 real manifest/replay BLOCKED. AQ-206 DEFER oleh owner, bukan gate wajib. Tidak ada Phase 03.

| G02-A | Status |
|---|---|
| Interface dan normalisasi fixture | PASS |
| Regression matrix | PASS |
| Historical collector nyata dan recovery abrupt | BLOCKED |
| Security scan/SBOM | BLOCKED |
| Verdict G02-A | BLOCKED |
| G02-B: data rights evidence | PARTIAL; lisensi eksplisit, kelayakan akses belum dituntaskan |
| G02-B: actual data, verified manifest/replay | BLOCKED |
| Verdict G02-B | BLOCKED |

## 8. File berubah
Implementasi: azworxquant/contracts.py, azworxquant/config.py, configs/paper.toml, azworxquant/market_data/core.py, dataset.py, indodax.py (modifikasi); providers.py, archive_run.py, tests/test_provider_archive.py (baru).
Dokumentasi: AGENTS.md, MASTER_PRD.md, MASTER_PLAN.md, PROJECT_STATE.md, ARCHITECTURE.md, TASKS.md, CHANGELOG.md, DATA_SPEC.md, TEST_PLAN.md, RESEARCH_DATABASE.md, RISK_POLICY.md, SECURITY.md, docs/licenses/phase02.md; ADR baru docs/adr/0005-historical-provider.md. Tidak ada file dihapus. Register JSON riset belum diselaraskan; beberapa status historis pada dokumen tetap ada, amendment terbaru berlaku.

## 9. Keputusan engineering dan batasan
Pemilihan BTC/USDT dan Binance Vision; penggunaan arsip bulanan alih-alih REST klines live; target tahun 2025; hash checksum vendor dan penyimpanan ZIP; pembatasan opt-in AQ_ARCHIVE_PURPOSE; mempertahankan fixture legacy dan CI websocket. Ini keputusan implementasi dalam mandat owner, bukan izin komersial atau trading. Gate purpose adalah guardrail bukan verifikasi legal; terms blob dipin tetapi perubahan terms tidak dicek otomatis. Program belum memiliki resume ledger khusus archive_run; ulang download menghasilkan receipt baru. Replay deterministik berlaku untuk receipt yang sama, bukan receipt timestamp berbeda. Parser dan storage baru belum diaudit independen. Tidak ada perubahan approval, komunikasi Indodax, merge atau deployment.

## 10. GitHub dan langkah berikut
- [Branch](https://github.com/muhammadfahrulazwar/azworxquant/tree/feature/phase-02-market-data)
- [Draft PR #1](https://github.com/muhammadfahrulazwar/azworxquant/pull/1), deskripsi diperbarui, target develop, tidak merge.
- [Commit dokumentasi] (https://github.com/muhammadfahrulazwar/azworxquant/commit/d73ff821b5ce96f45359de96d471232d1ab584b2)
- Laporan disimpan pada commit tersendiri; SHA commit laporan tidak dapat ditulis ke dirinya sendiri dan dirujuk lewat tautan hasil publikasi.
- Setelah verifikasi terms umum dan akses sah, instal kandidat hash-pinned dalam venv, set AQ_MODE=paper serta AQ_ARCHIVE_PURPOSE=private-noncommercial-historical-research, jalankan python -m azworxquant.market_data.archive_run --year 2025 --root data/binance-2025. Jangan bypass HTTP denial; jangan publish raw data. Catat manifest dan checksum aktual, validasi query/replay.
- Uji fixture archive-to-Parquet, restart subprocess dengan os._exit, concurrency dan interrupted publication. Lakukan pip-audit/OSV, SBOM dan license/provenance audit. Ajukan audit independen setelah G02-A/B terpenuhi. Jangan mulai Phase 03.

**Final verdict: NOT READY.** Pivot dan tes regresi berhasil, real data dan security belum dituntaskan.
