# AzworxQuant V6.1 — Laporan Implementasi Mission 03

**7 Desember 2026 · Batch integrasi open source II**  
Implementasi `830063488eee35c721ce8273397e072766856113`, berbasis `a242ebfe1e8d130ff23e3d7435dee9eb2fbd82cb`. [Commit implementasi](https://github.com/muhammadfahrulazwar/azworxquant/commit/830063488eee35c721ce8273397e072766856113) · [Draft PR #2](https://github.com/muhammadfahrulazwar/azworxquant/pull/2)

## Putusan penerimaan

| Area | Putusan | Bukti |
| --- | --- | --- |
| Migrasi fixture RC10 | **Lulus evaluasi terisolasi** | S0/S1 cocok pada tujuh skenario dan deterministik ketika diulang. Integrasi reguler menunggu tinjauan native dan ruang lingkup data. |
| Strategi S2 | **Lulus teknik fixture** | BOS/CHoCH M1 memicu kandidat sinyal. Tes order block, waktu tersedianya fitur, prefix invariance dan kill switch lulus. |
| Ledger | **Lulus recovery replay sintetis** | Fill, kas dan posisi ditulis atomik. Restart merekonsiliasi checkpoint melalui replay dari awal. |
| Impor historis | **Lulus validator fixture, data nyata tertahan** | Format HistData EST dan CSV UTC tervalidasi pada input buatan. Nol sesi nyata diperoleh. |
| Dashboard | **Lulus render lokal** | Candlestick bid M1, marker/tabel fill dan kas akhir dibaca dari ledger SQLite melalui HTML statis. |

## Komponen dan provenance

| Komponen | Status Mission 03 | Integrasi |
| --- | --- | --- |
| NautilusTrader V1 1.231.0 | CLONED, REVIEWED, INSTALLED, EXECUTED, INTEGRATED sebelumnya | Regresi fixture S0/S1 di venv terpisah. |
| NautilusTrader V2 RC10 | CLONED, REVIEWED, INSTALLED, EXECUTED, ADAPTED, INTEGRATED di jalur evaluasi | Checkout lama `09d9233f940a52eeba235063367dc3338cd15313`, tag `v2.0.0rc10`. Adapter memakai `BacktestEngine`, `OneTickSlippageFillModel`, `StaticLatencyModel`, `Strategy.on_quote` dan `Portfolio.is_net_flat`. |
| Smart Money Concepts | CLONED, REVIEWED, ADAPTED | Checkout `1b62fd6c41e1f508e7ed76831a039fa4c82d42f6`. `smc.ob` dan struktur sebagai referensi. Definisi lokal memakai bid OHLC tanpa menebak volume atau mengubah event lama. |
| SQLite stdlib | EXECUTED, INTEGRATED | Ledger checkpoint baru. Arsip snapshot Mission 02 tetap dapat dibuka melalui jalur yang ada. |
| TradingView Lightweight Charts 5.3.0 | REVIEWED, EXECUTED, INTEGRATED | Sumber tag dan `gitHead` npm cocok pada `0bad38a070220e6315aa779bb80483fe97cf6d1b`. Ekspor menggunakan `createChart`, `CandlestickSeries` dan `createSeriesMarkers`. |
| Penyimpanan V5 | REVIEWED, INTEGRATED melalui reuse | Impor XAU menggunakan checksum dan publikasi file immutable dari `market_data.core`. Berkas V5 tidak diubah. |

FastAPI, Polars dan DuckDB tidak dibutuhkan untuk membaca satu hasil SQLite dan menghasilkan HTML. Model prediksi, agen AI, konektor kripto dan Solana tetap terisolasi. [Matriks integrasi](../v6/INTEGRATION_MATRIX.md) · [Panduan reproduksi](../v6/MISSION_03_RUNBOOK.md)

## Migrasi, biaya dan paritas

Kedua engine dijalankan dalam proses terpisah dengan layer risiko yang sama. Adapter memeriksa harga bid/ask dalam Decimal dengan dua tempat desimal, timestamp event dan init, urutan quote termasuk dua quote berbeda pada timestamp identik, waktu fill, arah, jumlah 1 oz, komisi, saldo dan status posisi. Venue memakai akun simulasi CASH long/flat. Latensi native nol, dengan penundaan order 100 ms di layer strategi. Satu tick slippage dan biaya USD 0,25 per fill dipertahankan.

Percobaan awal `ProbabilisticFillModel` di RC10 memberi harga BUY USD 2.001,58, sementara V1 memberi USD 2.001,57. Implementasi RC10 dapat menggeser book simulasi dan menambahkan probabilitas slippage saat matching. Adapter final memilih `OneTickSlippageFillModel` dan tidak mengaktifkan tambahan probabilistik. Callback Python yang gagal direkam dan membuat replay gagal setelah loop engine kembali.

| Skenario paritas | Hasil |
| --- | --- |
| S0 kontrol | Tidak ada fill dan kas USD 10.000,00. |
| S1 round trip | BUY USD 2.001,57 pada quote 95, SELL USD 2.001,93 pada quote 112, flat dan kas USD 9.999,86. |
| Kill switch | Entry ditolak dengan `risk_halted`, tanpa fill. |
| Spread melebar | Entry ditolak dengan `spread_limit`, tanpa fill. |
| Sinyal kedaluwarsa | Entry ditolak dengan `expired_signal`, tanpa fill. |
| Gap melewati stop | Exit USD 1.990,99, flat, halt aktif dan kas USD 9.988,92. |
| Timestamp ganda | Quote berbeda pada timestamp sama diproses sesuai urutan pada kedua engine. |

Semua skenario diulang per engine. Komparator menyamakan representasi Decimal kas, ekuitas, P&L dan drawdown serta mengecualikan field versi engine. Payload lainnya, termasuk order, fill, timestamp, fee dan status, cocok persis. Digest V1 Mission 01 tetap `1a8048400f68da1cbb0d9afb27b10c65f29a2080ac4924d2a177bffe6dad6061` untuk S0 dan `37abb5fd4eedf1d6cff1dbf62bfaadd81d9bbc350a893f4af176d07e949a1eb1` untuk S1.

## S2, order block dan recovery

S2 memakai BOS/CHoCH M1 yang diumumkan saat bar konfirmasi tersedia. Break naik membuat kandidat entry long, break turun membuat kandidat exit, dan aturan stop, time exit serta penolakan risiko tetap berlaku. Order block didefinisikan sebagai rentang high/low bar berlawanan terakhir sejak pivot referensi dan sebelum bar yang menutup menembus level. Event diterbitkan saat break terkonfirmasi. FVG, sweep dan order block juga dicatat untuk inspeksi, sementara sinyal S2 hanya menggunakan BOS/CHoCH.

- Fixture utama S2 menghasilkan dua fill, BUY USD 2.002,27 dan SELL USD 2.000,90 karena stop. Biaya total USD 0,50, kas akhir **USD 9.998,13**, posisi flat dan P&L sintetis **−USD 1,87**. Kill switch menghasilkan nol fill. Fixture utama tidak memuat order block yang memenuhi definisi. Tes terarah menggunakan bar buatan untuk membuktikan satu order block bullish dan waktu konfirmasinya.
- Ledger mempublikasikan checkpoint untuk setiap fill beserta kas dan status posisi, lalu menyimpan bukti final ketika seluruh replay cocok. Setelah gangguan yang disuntikkan tepat setelah commit fill pertama, SQLite memuat satu checkpoint dan belum memiliki hasil final. Restart mengulang input, mencocokkan checkpoint, menulis fill kedua, dan finalisasi berhasil. Rerun identik memakai ID `ff09bab096f0806ed7ee2d614a66c0967e759b099b81852510c8106207410fa0`. Checkpoint yang sengaja diubah ditolak. Recovery dibuktikan dengan injeksi exception dan buka ulang database. Mekanismenya replay dari awal, sehingga pemulihan posisi dari state engine terserialisasi berada di luar batch ini.
- Dashboard menyertakan bundle chart, lisensi Apache 2.0 dan atribusi TradingView. Playwright dan Chromium headless memverifikasi kanvas serta dua baris fill dari HTML yang sama dengan artefak ekspor, dengan akses HTTP diblokir. Workspace Chromium melarang navigasi file langsung. Pengujian memuat isi dokumen ke halaman headless, dengan seluruh script chart tetap berjalan. Dashboard tidak memerlukan layanan HTTP.

Hasil fixture menunjukkan perilaku simulasi. Penilaian profitabilitas menunggu data historis berizin dan evaluasi yang memadai.

## Dependensi dan keamanan

- Wheel RC10 CPython 3.13 Linux x86-64 mempunyai SHA-256 `95a69f10da998add261980d0d9e4555c1c2529561f8b06b9a97eab4ad4273df6`, cocok dengan PyPI dan pin CI. Metadata lisensi `LGPL-3.0-only`. Tidak ada dependensi inti Python, termasuk `fsspec`. Pemindaian OSV titik waktu melaporkan nol advisory bagi versi RC10. Pemeriksaan ELF menemukan dependensi dinamis standar `libgcc_s`, `libm`, `libc` dan loader Linux. Audit SBOM Rust tertanam masih terbuka.
- Paket npm Lightweight Charts 5.3.0 cocok dengan `dist.integrity` SHA-512. Bundle JS SHA-256 `338a625ece52c5b85fb026e222dad5d0f365f745060afbfae96bda91636142e9`, lisensi SHA-256 `70c9d5382506dd184465425c08a99ad9bd6d9ac1313c252968ba0b585e5ef823`. OSV melaporkan nol advisory bagi versi tersebut. Bundle dan lisensi diverifikasi sebelum dipakai eksportir.
- V1 masih memiliki batasan `fsspec==2026.2.0` karena CVE-2026-104851. Lingkungan V1 tetap hanya untuk regresi fixture. [Advisory](https://github.com/advisories/GHSA-27vj-qcqg-25rc)

## Sesi XAU/USD nyata

**0 file dan 0 tick nyata diperoleh.** Spesifikasi publik HistData dapat dibuka dan mendokumentasikan format Generic ASCII. Ketentuan Dukascopy memuat batasan penggunaan dan pemrosesan data. Halaman API ekspor broker MQL5 mengembalikan HTTP 403 saat diperiksa ulang. Batch ini tidak menerima lisensi atau mengakses akun broker. [HistData](https://www.histdata.com/f-a-q/data-files-detailed-specification/) · [Dukascopy](https://www.dukascopy.com/swiss/english/legal-pages/terms-of-use/) · [MQL5](https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py)

**Tindakan owner untuk membuka validasi nyata:** sediakan satu file sesi XAU/USD yang diperoleh secara sah beserta bukti yang mengizinkan pemrosesan lokal dan retensi untuk riset. Sertakan penerbit/feed, checksum, zona waktu dan batas sesi, spesifikasi presisi instrumen, serta identitas pemberi izin. Simpan di luar repo dan gunakan manifest pada panduan reproduksi. CLI impor uji berhasil memvalidasi dua tick sintetis dan menyimpan ulang secara idempoten dengan checksum dan manifest. Impor historis tetap terpisah dari jalur engine.

## Verifikasi dan batas keputusan

- Venv V1 plus paket V5 menjalankan 102 tes, **99 lulus dan 3 skip khusus RC10**. Venv RC10 menjalankan **7/7** tes Mission 03, termasuk recovery, fail-closed callback, integritas impor, prefix invariance dan penolakan risiko. Komparator menyelesaikan tujuh skenario dengan dua eksekusi per skenario per engine.
- Keputusan batch ini mencakup definisi order block dari bar berlawanan terakhir, pemilihan BOS/CHoCH M1 bagi S2, checkpoint per fill dengan replay dari awal, dan HTML statis untuk menghindari service tambahan. Paritas yang dilaporkan berlaku pada fixture yang diuji. Migrasi reguler tetap tertahan sambil menunggu audit dependensi native dan validasi data berizin.

Attestation wheel RC10 diverifikasi dengan `pypi-attestations 0.0.30` melalui `verify pypi --repository https://github.com/nautechsystems/nautilus_trader`. Hasil `OK`. Metadata penerbit mencatat workflow GitHub `build.yml` pada environment `release`.

| Workflow pada commit implementasi | Push | Draft PR #2 |
| --- | --- | --- |
| Foundation CI | [Lulus](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47799638334) | [Lulus](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47799650279) |
| V6 isolated engine candidate | [Lulus](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47799638347) | [Lulus](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47799650246) |
