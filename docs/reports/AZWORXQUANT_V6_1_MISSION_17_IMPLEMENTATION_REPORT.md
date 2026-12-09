# Laporan implementasi V6.1 Mission 17

Data Engine Lab memproses hingga **5.142.425 tick XAU/USD sintetis** dan menghasilkan statistik, distribusi spread, serta candle kausal yang identik dengan referensi untuk keempat ukuran. Polars mempercepat agregasi pada ukuran besar. DuckDB memberikan query count tercepat dan memakai peak RSS terendah pada run terbesar. Jalur default tetap Python standar, dan SQLite tetap menyimpan simulasi, riset, dan prediksi yang otoritatif.

Baseline `b8b85661df50bf8fbfbcdb19b9fe9cab9ef9aa44` diverifikasi pada cabang `feature/v6-integration-mvp`. SHA implementasi tersedia melalui `git log --diff-filter=A -1 --format=%H -- docs/reports/AZWORXQUANT_V6_1_MISSION_17_IMPLEMENTATION_REPORT.md`. Hasil Actions untuk SHA yang dipush dicatat pada draft PR. [Draft PR #2](https://github.com/muhammadfahrulazwar/azworxquant/pull/2)

## Benchmark Cloud

Cloud Linux x86-64 menjalankan CPython 3.12.14 pada AMD EPYC 9V74, dengan kuota 2 CPU dan 8 GiB RAM. Tiap ukuran/backend memakai subprocess terpisah, satu pengukuran cold dan tiga pengukuran warm. Cold mencakup setup backend, snapshot lokal dan query pertama, setelah interpreter memulai worker. Mesin memakai dua thread Polars dan satu thread DuckDB. Agregasi mengukur ringkasan lengkap kedua partisi, termasuk histogram spread dan candle 1/5/15 menit. Throughput membagi total baris dengan median durasi agregasi. Ketiga jalur membaca artefak Parquet yang sama. Cache filesystem sistem operasi tidak dikosongkan.

| Tick | Backend | Cold (s) | Agregasi median [min–maks] (s) | Query count (s) | Tick/detik | Peak RSS (MiB) | CPU total worker (s) |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10.000 | reference | 0,119 | 0,018 [0,017–0,019] | 0,009 | 557.428 | 91,445 | 0,255 |
| 10.000 | polars | 0,143 | 0,023 [0,016–0,025] | 0,008 | 438.165 | 112,098 | 0,307 |
| 10.000 | duckdb | 0,312 | 0,016 [0,016–0,021] | 0,002 | 608.942 | 104,160 | 0,567 |
| 100.000 | reference | 0,295 | 0,149 [0,143–0,163] | 0,065 | 672.882 | 140,777 | 1,374 |
| 100.000 | polars | 0,125 | 0,022 [0,021–0,026] | 0,011 | 4.609.515 | 177,820 | 0,837 |
| 100.000 | duckdb | 0,340 | 0,055 [0,053–0,102] | 0,005 | 1.812.070 | 106,645 | 0,774 |
| 1.000.000 | reference | 2,184 | 1,436 [1,409–1,478] | 0,615 | 696.211 | 160,516 | 12,468 |
| 1.000.000 | polars | 0,315 | 0,152 [0,147–0,162] | 0,071 | 6.592.350 | 204,500 | 6,950 |
| 1.000.000 | duckdb | 0,730 | 0,445 [0,423–0,493] | 0,033 | 2.247.997 | 108,941 | 2,381 |
| 5.142.425 | reference | 11,687 | 7,714 [7,581–7,824] | 3,318 | 666.674 | 177,672 | 66,814 |
| 5.142.425 | polars | 1,229 | 0,762 [0,695–0,777] | 0,351 | 6.751.188 | 207,453 | 32,692 |
| 5.142.425 | duckdb | 2,668 | 2,256 [2,239–2,303] | 0,174 | 2.279.678 | 114,836 | 10,201 |

Pada ukuran terbesar, median agregasi turun dari 7,713 s (referensi) menjadi 0,762 s (Polars) dan 2,256 s (DuckDB). Median query count DuckDB 0,174 s. Pembuatan dataset awal menghabiskan 3,637 s untuk generator dan hash sumber, 11,036 s untuk validasi Polars plus pembanding referensi, 1,973 s untuk penulisan Parquet, dan 1,964 s untuk round-trip. Pada lintasan ukur terpisah, validasi warm referensi 3,943 s, sedangkan Polars 6,079 s. Karena biaya membentuk frame dari Python, validasi referensi tetap default. Pembuatan ulang dataset terbesar menghasilkan manifest dan hash logis yang sama. Run ulang tersebut memakai 25,19 detik wall, 25,85 detik CPU dan peak RSS 276,5 MiB sebelum verifikasi logis. Sampel mentah, median, min–maks, waktu generator, dan hash tiap partisi ada pada bukti JSON.

Parquet Zstd untuk 5.142.425 baris memakai **39.485.278 byte** atau sekitar **37,7 MiB**, dengan rasio **4,17×** terhadap representasi logis empat int64 per baris. Dataset terbesar memuat 3.428.283 timestamp yang sama dengan tick sebelumnya, 10.305 duplikat harga dan timestamp, 420 inversi capture order serta 24 menit kosong. Dataset benchmark valid, sementara fixture tes terpisah menguji crossed quotes, harga nol, float, presisi berlebih dan boundary sesi.

## Integritas dan cakupan

| Komponen | Status | Hasil |
| --- | --- | --- |
| Schema, Parquet, dan query | VERIFIED — sintetis | Byte Parquet dan hash logis dipisahkan. Publikasi immutable per part dan manifest terakhir. Round-trip cocok per baris. |
| Polars 2.2.0 | VERIFIED — sintetis | Wheel MIT dan publisher diverifikasi. Agregasi opt-in, validasi diuji terhadap referensi. |
| DuckDB 1.4.4 | VERIFIED — sidecar sintetis | Wheel MIT hash-pinned. SQL allowlisted, tanpa extension auto-install/auto-load. Akses remote dan file lokal yang tidak diizinkan ditolak. |
| Semantik riset S0/S1/S2 | VERIFIED — referensi sintetis | Candle, struktur dan input downstream tetap identik. S2 diuji hanya di jalur referensi dan belum mendapat paritas native. |
| Forecasting dan Council | VERIFIED — offline | Candle development dapat masuk jurnal prediksi baseline. Ringkasan numerik berasal dari SQLite tersegel. Council tetap melalui batas evidence development yang ada. |
| Data historis dan admisi | BLOCKED | Tidak ada akses HistData, build RC10, pin admisi, replay historis, perubahan risk, atau inference eksternal. |

Ruang adopsi V6 terpisah dari persetujuan V5. Polars, runtime Polars, dan DuckDB memakai wheel hash-pinned dan file lisensi paket. Query OSV untuk ketiga versi mengembalikan nol temuan. Publisher PyPI ketiga wheel Polars diverifikasi dengan `pypi-attestations`. DuckDB memakai wheel pin yang sama dengan audit Mission 16. Wheel Windows diperiksa hash dan provenance; runtime Windows belum diuji di Cloud. [ADR V6](../v6/ADR-0002-synthetic-analytical-sidecar.md)

## Pengujian

| Suite | Total | Lulus | Skip | Gagal |
| --- | ---: | ---: | ---: | ---: |
| Baseline mandatory Mission 16 | 226 | 213 | 13 | 0 |
| Offline core, CPython 3.12 | 238 | 215 | 23 | 0 |
| Analytics, intelligence, browser wajib, CPython 3.12 | 238 | 227 | 11 | 0 |
| Analytics, intelligence, DuckDB/WebSockets, NautilusTrader, CPython 3.13 | 238 | 227 | 11 | 0 |
| Regresi baru Mission 17 dengan browser | 12 | 12 | 0 | 0 |

Skip suite wajib 3.12 terdiri dari 5 tes NautilusTrader, 5 RC10 terisolasi, dan 1 engine opsional. Suite 3.13 melewati 5 tes RC10 serta 6 tes yang memerlukan Playwright atau aset chart pada venv tersebut. Suite offline mengikuti skip dependensi opsional lama dan melewati 6 tes adapter serta browser Mission 17. Dashboard ukuran penuh diperiksa pada Chromium dengan 12 baris hasil, dua pilihan metrik, dan tiga status gate tertutup.

Mission 18 dapat memakai sidecar read-only untuk tabel kualitas, ringkasan development dan visualisasi benchmark. Pertahankan checkout terpisah dari data lokal, query allowlist, serta SQLite sebagai ledger otoritatif. Tenggat publikasi RC10 tetap 10 Desember 2026 pukul 10:08:15.108030 WIB.

[Runbook](../v6/MISSION_17_RUNBOOK.md) · [Bukti Mission 17](../v6/MISSION_17_EVIDENCE.json)
