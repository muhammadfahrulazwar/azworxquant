# AzworxQuant V6.1 — Laporan Implementasi Mission 02

**7 Desember 2026 · [Draft PR #2](https://github.com/muhammadfahrulazwar/azworxquant/pull/2)**

## Ringkasan

Mission 02 menambahkan pengamatan struktur pasar kausal dan arsip SQLite pada replay XAU/USD sintetis. NautilusTrader 1.231.0, strategi S0/S1, dan kebijakan risiko independen melanjutkan baseline Mission 01. Pada 128 tick sintetis, S1 kembali menghasilkan dua fill, kas akhir USD 9.999,86 dan posisi flat. Kill switch menghasilkan nol fill. Pengujian lokal dengan paket kandidat lulus 95/95.

Dari 44 entri registri, 36 repositori berbeda diklon dalam 37 checkout. NautilusTrader memiliki checkout terpisah untuk V1 dan V2 RC10. RC10 lulus demonstrasi offline fanout dan menghilangkan dependensi fsspec dari metadata wheel, sedangkan adapter XAU/USD V1 belum kompatibel. Data XAU/USD historis berizin masih kosong.

## Akuisisi dan kajian komponen

Setiap checkout berada di `/workspace/upstreams`. Angka mencakup repositori dokumentasi Indodax dan tooling Binance Vision, yang dipisahkan dari layanan dan dataset yang dijelaskan oleh repositori itu. TimesFM 2.5 diklasifikasikan sebagai artefak model eksternal. Andra Markets, Claude Code, PumpPortal, Helius, DEX Screener, dan Obsidian juga dipisahkan sebagai produk atau layanan eksternal. Gemini-TradingAgents ditangguhkan karena beberapa proyek memakai nama serupa dan registri tidak membedakan identitasnya.

- **CLONED** berarti source checkout berhasil dengan SHA yang tercatat.
- **REVIEWED** berarti pemeriksaan terfokus pada komponen yang ditunjuk, manifest, dan berkas lisensi. Audit seluruh jalur executable, dependensi transitive, lisensi data/model dan kompatibilitas platform masih terbatas.
- **INSTALLED** berlaku pada Nautilus V1 dan RC10 di venv terpisah serta DuckDB 1.4.4 untuk regresi. SQLite sudah tertaut pada CPython.
- **EXECUTED** mencakup contoh Nautilus V1 dan RC10, pemeriksaan SMC dari source, DuckDB dalam regresi V5, dan SQLite melalui pengujian replay. Satu pemeriksaan FVG digunakan untuk SMC karena tes upstream yang lebih luas membaca data EUR/USD dengan hak yang belum diverifikasi.
- **INTEGRATED** mencakup Nautilus V1 yang dipakai ulang dan SQLite yang baru dihubungkan. Definisi FVG SMC diadaptasi secara kausal. Paket SMC tidak diimpor dari runtime.

Rincian file, simbol, arsitektur komponen, risiko dependensi dan keputusan per kandidat tersedia dalam [inventaris sumber](../v6/OPEN_SOURCE_COMPONENT_INVENTORY.md), [provenance JSON](../v6/UPSTREAM_PROVENANCE.json) dan [matriks integrasi](../v6/INTEGRATION_MATRIX.md).

## Implementasi dan arsitektur

| Area | Hasil |
| --- | --- |
| Input | Parser fixture bid/ask yang diwarisi memvalidasi urutan, presisi, UTC dan identitas SHA-256. Fixture CSV lokal tetap satu-satunya input CLI riset. |
| Runtime | S0/S1 dan kebijakan risiko yang diwarisi mengevaluasi quote dalam NautilusTrader 1.231.0. Venue CASH sintetis menangani order dan fill. |
| Struktur | M1/M5/M15 memakai tiga bar konsekutif. Pivot dan FVG tersedia setelah bar kanan dikonfirmasi. BOS/CHoCH menggunakan penutupan terhadap level pivot yang sudah tersedia. Sweep mencatat wick yang melewati level dan ditutup kembali. Interval kosong mereset state. |
| Bukti | SQLite menyimpan snapshot final berbasis digest, termasuk waktu fitur, keputusan, order, fill, kas dan status posisi. Pengulangan idempoten. Transaksi terjadi setelah replay sukses. |
| Status | Belum ada penggantian atau penghapusan komponen V5/V6. Order block, resume posisi intra-run, antarmuka dashboard dan AI ditangguhkan. |

SMC upstream memberi label FVG pada bar tengah setelah melihat bar kanan, dan dapat menghitung mitigasi menggunakan harga masa depan. Pengamatan baru mencatat waktu konfirmasi tanpa menulis ulang event lama. Fitur tidak mengendalikan order. Engine dan kebijakan risiko yang sama melayani replay biasa maupun CLI riset. [Arsitektur V6.1](../v6/ARCHITECTURE_V6.1.md)

## Audit dependensi dan lisensi

| Kandidat | Hasil |
| --- | --- |
| Nautilus 1.230.0 dan 1.231.0 | Keduanya mewajibkan `fsspec==2026.2.0`. Nautilus 1.231.0 adalah rilis stabil terbaru Nautilus yang tersedia dari PyPI saat diperiksa. |
| fsspec | CVE-2026-104851 / GHSA-27vj-qcqg-25rc terkonfirmasi dari OSV dan GitHub. Rentang terdampak ≥0.9.0 dan <2026.6.0. Baseline dipertahankan untuk fixture bawaan dan resolusi dependency tidak dioverride. |
| Nautilus RC10 | Hash wheel Linux CPython 3.13 cocok dengan PyPI. Tidak ada dependensi inti fsspec. `examples/backtest/signal_reentrancy.py fanout` keluar 0. Impor `nautilus_trader.backtest.engine` keluar 1 dengan `ModuleNotFoundError`. Migrasi dan paritas XAU/USD belum lulus. |
| Lisensi | LGPL untuk Nautilus, MIT untuk SMC, public domain untuk SQLite. Freqtrade dan Flowsurface bersifat GPL dan tetap terpisah. Lisensi bobot dan dataset memerlukan verifikasi masing-masing. |

Tujuh belas wheel dicocokkan ke SHA-256 PyPI dan diperiksa melalui OSV. Satu temuan unik muncul pada fsspec dengan dua ID OSV. `pip check` lulus untuk lingkungan V1. SBOM memuat versi dan hash persis wheel serta versi SQLite tertaut. Audit komponen native, attestation distribusi, serta pemindaian SQLite di luar ekosistem PyPI belum tuntas. [SBOM](../v6/MISSION_02_SBOM.cdx.json) · [Register lisensi](../v6/DEPENDENCY_LICENSE_REGISTER.md) · [Advisory](https://github.com/advisories/GHSA-27vj-qcqg-25rc)

## Hasil runtime dan pengujian

| Skenario | Hasil |
| --- | --- |
| S0 | 0 fill, USD 10.000,00, digest replay `1a8048400f68da1cbb0d9afb27b10c65f29a2080ac4924d2a177bffe6dad6061` |
| S1 | 2 fill, USD 9.999,86, flat, digest replay `37abb5fd4eedf1d6cff1dbf62bfaadd81d9bbc350a893f4af176d07e949a1eb1` |
| Arsip S1 | 26 event struktur. M1 mencatat 20 FVG, 3 pivot dan 1 BOS. M5 mencatat 1 FVG dan 1 pivot. Digest `8adb424391f21f9b87edae38cd4335d8b98a4dff4e499e449962f7f8ff8def4b` |
| Arsip kill switch | 0 fill, `risk_halted`, penolakan tercatat, digest `cca3fc4f3ad4b66b0ccb9b97245bc7c61a1c126665a16ec35595f48ee473f386` |
| Mode live | CLI keluar 1 sebelum membuat file SQLite. |
| Contoh upstream | Quickstart V1 yang telah diadaptasi untuk CASH dan long/flat berjalan sukses. Demo fanout RC10 berjalan sukses. Pembandingan SMC memverifikasi batas FVG dan backfill di candle tengah pada tiga candle sintetis. |
| Regresi penuh lokal | `AQ_REQUIRE_CANDIDATES=1 AQ_REQUIRE_V6_ENGINE=1 python -m unittest discover -s tests -q` pada Linux x86-64, glibc 2.41, CPython 3.12.14. Total 95 lulus, termasuk kasus baru prefix invariance, gap, reopening/deduplikasi dan penolakan risiko. |
| Regresi lokal tanpa paket kandidat | 87 lulus, 8 skip dari 95. |
| Pengukuran lokal | Satu proses CLI S1 selesai sekitar 1,31 detik dan proses kill switch sekitar 0,99 detik, termasuk startup. File SQLite dua replay berukuran 20.480 byte. Suite penuh sekitar 5,40 detik. Pengukuran satu kali, tanpa klaim latensi eksekusi atau benchmark lintas platform. |

Digest S0/S1 di atas identik dengan Mission 01. Fixture memuat 128 tick, 31 bar M1, 6 bar M5 dan 2 bar M15. Lookup arsip setelah koneksi ditutup memvalidasi digest, posisi flat, fill dan penolakan. [Bukti replay tersimpan](../v6/MISSION_02_REPLAY_EVIDENCE.json)

## Data nyata dan blocker

**0 file dan 0 tick XAU/USD nyata diakuisisi.** FAQ HistData menyebut XAU/USD. Ketentuan Dukascopy memuat pembatasan penggunaan nonkomersial. Dokumentasi MQL5 mengembalikan HTTP 403 saat diperiksa ulang. Belum ada file sesi dengan izin dan provenance yang cocok untuk pengolahan di lingkungan ini. G1 tetap tertahan. Kelayakan strategi dan biaya pasar belum dapat dinilai dari satu fixture. [FAQ HistData](https://www.histdata.com/f-a-q/) · [Ketentuan Dukascopy](https://www.dukascopy.com/swiss/english/legal-pages/terms-of-use/) · [Referensi MQL5](https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py)

## Keputusan engineering dan batch berikutnya

- SQLite stdlib dipilih untuk snapshot lokal atomik. Bukti yang sudah selesai bertahan setelah restart. Jurnal ini belum merekonsiliasi order terbuka saat proses terputus.
- Pivot satu bar di kiri/kanan, satu level terakhir per arah, dan reset pada gap dipilih sebagai definisi awal. Uji prefix memastikan event yang sudah terlihat tidak berubah. S1 tetap memakai EMA dan konteks trend yang diwarisi.
- Prioritas batch berikutnya ialah adapter RC10 yang membuktikan paritas tick, fill, saldo, posisi dan penolakan risiko. Lanjutkan dengan pilot satu sesi berizin, rekonsiliasi dan evaluasi kronologis sebelum menilai hasil ekonomi.

## GitHub dan CI

Pekerjaan meneruskan branch `feature/v6-integration-mvp` dari `f73818910b2d8aec0a502a472a4d907d8f6def14`. Commit implementasi `eadc30baf6acae8d284e7ed7f6f2e777ff2f0398` dikirim fast-forward. Draft PR #2 menerima implementasi, dokumentasi dan laporan. [Commit implementasi](https://github.com/muhammadfahrulazwar/azworxquant/commit/eadc30baf6acae8d284e7ed7f6f2e777ff2f0398) · [Draft PR #2](https://github.com/muhammadfahrulazwar/azworxquant/pull/2)

| Workflow pada commit implementasi | Push | Pull request |
| --- | --- | --- |
| Foundation CI | [9/9 sukses](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47797327089) | [9/9 sukses](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47797338515) |
| V6 isolated engine candidate | [1/1 sukses](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47797327168) | [1/1 sukses](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47797338485) |

## Revisi dan lokasi checkout

| Sumber | SHA commit | Lokasi lokal | Bukti |
| --- | --- | --- | --- |
| [Indodax](https://github.com/btcid/indodax-official-api-docs/tree/8d1b4097933ba793af841d849bf7d9c51f009e9d) | `8d1b4097933ba793af841d849bf7d9c51f009e9d` | `/workspace/upstreams/data/indodax-official-api-docs` | CLONED, REVIEWED |
| [CCXT](https://github.com/ccxt/ccxt/tree/cd8f0d53209ccdce049e9025d6bab1c83db395b4) | `cd8f0d53209ccdce049e9025d6bab1c83db395b4` | `/workspace/upstreams/data/ccxt` | CLONED, REVIEWED |
| [NautilusTrader](https://github.com/nautechsystems/nautilus_trader/tree/27a8e54e7ac3c57d6cbf8891f0283dfbaee97317) | `27a8e54e7ac3c57d6cbf8891f0283dfbaee97317` | `/workspace/upstreams/engine/nautilus_trader` | CLONED, REVIEWED, INSTALLED, EXECUTED, INTEGRATED |
| [Lightweight Charts](https://github.com/tradingview/lightweight-charts/tree/5d84360515191a2ca12df9f847b386433b2f88c3) | `5d84360515191a2ca12df9f847b386433b2f88c3` | `/workspace/upstreams/ui/lightweight-charts` | CLONED, REVIEWED |
| [Freqtrade](https://github.com/freqtrade/freqtrade/tree/ee42187fb0dba8ba1972df298b256976ea3c5310) | `ee42187fb0dba8ba1972df298b256976ea3c5310` | `/workspace/upstreams/engine/freqtrade` | CLONED, REVIEWED |
| [Qlib](https://github.com/microsoft/qlib/tree/8a165037314818e6d6b93dc165841e5582063a74) | `8a165037314818e6d6b93dc165841e5582063a74` | `/workspace/upstreams/research/qlib` | CLONED, REVIEWED |
| [Vibe-Trading](https://github.com/HKUDS/Vibe-Trading/tree/9aeed407cff2bce20b30c926843d79d447716eb6) | `9aeed407cff2bce20b30c926843d79d447716eb6` | `/workspace/upstreams/agents/Vibe-Trading` | CLONED, REVIEWED |
| [Hummingbot](https://github.com/hummingbot/hummingbot/tree/3351adad0a09f6a57a202219d3e52fe794672421) | `3351adad0a09f6a57a202219d3e52fe794672421` | `/workspace/upstreams/execution/hummingbot` | CLONED, REVIEWED |
| [Kronos](https://github.com/shiyu-coder/Kronos/tree/67b630e67f6a18c9e9be918d9b4337c960db1e9a) | `67b630e67f6a18c9e9be918d9b4337c960db1e9a` | `/workspace/upstreams/model/Kronos` | CLONED, REVIEWED |
| [FinRobot](https://github.com/AI4Finance-Foundation/FinRobot/tree/27c21a27fc38b3c15adf912a76e3188310c812ae) | `27c21a27fc38b3c15adf912a76e3188310c812ae` | `/workspace/upstreams/agents/FinRobot` | CLONED, REVIEWED |
| [RD-Agent](https://github.com/microsoft/RD-Agent/tree/484776c211e4fbbeef03e0ec00d6bbee7362a4f4) | `484776c211e4fbbeef03e0ec00d6bbee7362a4f4` | `/workspace/upstreams/research/RD-Agent` | CLONED, REVIEWED |
| [TradingAgents](https://github.com/TauricResearch/TradingAgents/tree/647ae8b7dde9571767a466cae08fe4290ef58f22) | `647ae8b7dde9571767a466cae08fe4290ef58f22` | `/workspace/upstreams/agents/TradingAgents` | CLONED, REVIEWED |
| [Condor](https://github.com/hummingbot/condor/tree/2d8f563667eaa1dcadc7ed7848a29a10d095df54) | `2d8f563667eaa1dcadc7ed7848a29a10d095df54` | `/workspace/upstreams/agents/condor` | CLONED, REVIEWED |
| [FinRL](https://github.com/AI4Finance-Foundation/FinRL/tree/d08e638dc7cafd374a631d48573ad354b37687ad) | `d08e638dc7cafd374a631d48573ad354b37687ad` | `/workspace/upstreams/model/FinRL` | CLONED, REVIEWED |
| [Flowsurface](https://github.com/flowsurface-rs/flowsurface/tree/2dc5669a1a6f74283fb7f0643e8f9552897fb3ed) | `2dc5669a1a6f74283fb7f0643e8f9552897fb3ed` | `/workspace/upstreams/ui/flowsurface` | CLONED, REVIEWED |
| [TimesFM 3](https://github.com/google-research/timesfm/tree/918df02c9d366b2145bc5876135fa2131d3ed2a6) | `918df02c9d366b2145bc5876135fa2131d3ed2a6` | `/workspace/upstreams/model/timesfm` | CLONED, REVIEWED |
| [OpenBB](https://github.com/openbq-org/OpenBB/tree/97d575ea360144bafb71e986040f27f9df5d6cef) | `97d575ea360144bafb71e986040f27f9df5d6cef` | `/workspace/upstreams/research/OpenBB` | CLONED, REVIEWED |
| [FinGPT](https://github.com/AI4Finance-Foundation/FinGPT/tree/791bac14167d301e9489d8ea4270c7452e5ff3ab) | `791bac14167d301e9489d8ea4270c7452e5ff3ab` | `/workspace/upstreams/model/FinGPT` | CLONED, REVIEWED |
| [LangAlpha](https://github.com/ginlix-ai/LangAlpha/tree/898575e9bf463e2648432f6b72040353fd9d8b38) | `898575e9bf463e2648432f6b72040353fd9d8b38` | `/workspace/upstreams/agents/LangAlpha` | CLONED, REVIEWED |
| [ai-hedge-fund](https://github.com/virattt/ai-hedge-fund/tree/5c553b5222044f6a5527bd377b4104c50ee0ad28) | `5c553b5222044f6a5527bd377b4104c50ee0ad28` | `/workspace/upstreams/agents/ai-hedge-fund` | CLONED, REVIEWED |
| [Day Trader Skill](https://github.com/Jakeschincariol/day-trader-skill/tree/3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd) | `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` | `/workspace/upstreams/agents/day-trader-skill` | CLONED, REVIEWED |
| [TradingView Indicator for AI Agents](https://github.com/roan-maverick/tradingview-indicator-for-ai-agents/tree/f1aa6ce185f943f1e825f638c10b1201ef0e1e0a) | `f1aa6ce185f943f1e825f638c10b1201ef0e1e0a` | `/workspace/upstreams/strategy/tradingview-indicator-for-ai-agents` | CLONED, REVIEWED |
| [JaneStreetETC22](https://github.com/EnriqueKhai/JaneStreetETC22/tree/35143714fb18506b7b4677c6cd47bc28b670307e) | `35143714fb18506b7b4677c6cd47bc28b670307e` | `/workspace/upstreams/strategy/JaneStreetETC22` | CLONED, REVIEWED |
| [Smart Money Concepts](https://github.com/joshyattridge/smart-money-concepts/tree/1b62fd6c41e1f508e7ed76831a039fa4c82d42f6) | `1b62fd6c41e1f508e7ed76831a039fa4c82d42f6` | `/workspace/upstreams/strategy/smart-money-concepts` | CLONED, REVIEWED, EXECUTED |
| [Textual](https://github.com/Textualize/textual/tree/5e5b7ef58b8c5572c13a3ff9027d756623661495) | `5e5b7ef58b8c5572c13a3ff9027d756623661495` | `/workspace/upstreams/ui/textual` | CLONED, REVIEWED |
| [Chronos](https://github.com/amazon-science/chronos-forecasting/tree/e92ce1f306e69c4a2f734057178dc33b7d11e218) | `e92ce1f306e69c4a2f734057178dc33b7d11e218` | `/workspace/upstreams/model/chronos-forecasting` | CLONED, REVIEWED |
| [OpenMausBot](https://github.com/milind-soni/OpenMausBot/tree/066e4877733013f1178a66056ad5d037db66d1f1) | `066e4877733013f1178a66056ad5d037db66d1f1` | `/workspace/upstreams/agents/OpenMausBot` | CLONED, REVIEWED |
| [Hermes](https://github.com/NousResearch/hermes-agent/tree/4519129183ad05333b8877b2702de8837e140565) | `4519129183ad05333b8877b2702de8837e140565` | `/workspace/upstreams/agents/hermes-agent` | CLONED, REVIEWED |
| [Graphify](https://github.com/Graphify-Labs/graphify/tree/da1245e367935c31d41d6ec99d9d9b6f6f213134) | `da1245e367935c31d41d6ec99d9d9b6f6f213134` | `/workspace/upstreams/agents/graphify` | CLONED, REVIEWED |
| [DuckDB](https://github.com/duckdb/duckdb/tree/000fa8f4db187dc6edf4694b40fd4a6336ee3270) | `000fa8f4db187dc6edf4694b40fd4a6336ee3270` | `/workspace/upstreams/data/duckdb` | CLONED, REVIEWED, INSTALLED, EXECUTED |
| [Polars](https://github.com/pola-rs/polars/tree/bb50785ef016b8eddbf5c637c9ee31761558aab8) | `bb50785ef016b8eddbf5c637c9ee31761558aab8` | `/workspace/upstreams/data/polars` | CLONED, REVIEWED |
| [FastAPI](https://github.com/fastapi/fastapi/tree/0124309edd2a59c8413716739e267c4f4e6e2d14) | `0124309edd2a59c8413716739e267c4f4e6e2d14` | `/workspace/upstreams/api/fastapi` | CLONED, REVIEWED |
| [SQLite](https://github.com/sqlite/sqlite/tree/b5cfd9aae8ea50bfb1a31b9171f06379220bb9f2) | `b5cfd9aae8ea50bfb1a31b9171f06379220bb9f2` | `/workspace/upstreams/data/sqlite` | CLONED, REVIEWED, EXECUTED, INTEGRATED |
| [HftBacktest](https://github.com/nkaz001/hftbacktest/tree/5f3ec40b2afb764e0fea112f941ed85523ef4e88) | `5f3ec40b2afb764e0fea112f941ed85523ef4e88` | `/workspace/upstreams/engine/hftbacktest` | CLONED, REVIEWED |
| [Binance Vision](https://github.com/binance/binance-public-data/tree/d571690eb66760763b0bd6e27e8cd35603c7e244) | `d571690eb66760763b0bd6e27e8cd35603c7e244` | `/workspace/upstreams/data/binance-public-data` | CLONED, REVIEWED |
| [LEAN](https://github.com/QuantConnect/Lean/tree/5871a1d2832b2e604d65060abce3ecd5d9a14c6a) | `5871a1d2832b2e604d65060abce3ecd5d9a14c6a` | `/workspace/upstreams/engine/Lean` | CLONED, REVIEWED |
| [NautilusTrader V2](https://github.com/nautechsystems/nautilus_trader/tree/09d9233f940a52eeba235063367dc3338cd15313) | `09d9233f940a52eeba235063367dc3338cd15313` | `/workspace/upstreams/engine/nautilus-v2` | CLONED, REVIEWED, INSTALLED, EXECUTED |
