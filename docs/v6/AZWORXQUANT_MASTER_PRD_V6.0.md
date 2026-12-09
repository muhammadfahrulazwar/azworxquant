# AZWORXQUANT - MASTER PRD V6.0

**AI Multi-Market Scalping System**  
7 Desember 2026 | Owner: Azwar | Status: proposal manajemen, siap untuk engineering kickoff; belum diimplementasikan.

## 1. Ringkasan dan alasan perubahan

V6 mengubah strategi pengembangan menjadi integration-first: gunakan engine, simulator, indikator, dan UI open-source yang sesuai, bukan menulis ulang keseluruhan sistem. Target pertama adalah satu alur XAU/USD scalping yang dapat dijalankan dan diuji dengan biaya Rp0. Pengembangan multi-market, prediksi AI, dan pembelajaran berkelanjutan mengikuti bukti, bukan menjadi prasyarat MVP.

V5 tidak dibuang. Pemeriksaan GitHub tanggal 7 Desember 2026 menunjukkan PR #1 tetap draft dan belum merge, feature head `1db6e5a02978edcee084ba8ae9d378a048cce0e8`, base `2c66087a9cb3e6daaa04ea0805f704a29c643340`. PROJECT_STATE.md di head tersebut mencatat G02-A PASS terbatas dan G02-B BLOCKED; nol candle nyata. Bukti 02G: CI run 47784450332, 9 job sukses, 74 kasus unik, 580 eksekusi lulus dan 12 skip menurut laporan; audit paket menemukan nol advisory OSV pada saat pemeriksaan. Bukti ini tidak otomatis berlaku pada V6.

Sumber internal: [PR #1](https://github.com/muhammadfahrulazwar/azworxquant/pull/1), [PRD V5](https://github.com/muhammadfahrulazwar/azworxquant/blob/1db6e5a02978edcee084ba8ae9d378a048cce0e8/MASTER_PRD.md), [project state](https://github.com/muhammadfahrulazwar/azworxquant/blob/1db6e5a02978edcee084ba8ae9d378a048cce0e8/PROJECT_STATE.md), [candidate register](https://github.com/muhammadfahrulazwar/azworxquant/blob/1db6e5a02978edcee084ba8ae9d378a048cce0e8/docs/research/candidates.json), [CI 02G](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47784450332).

## 2. Product vision

Satu sistem lokal yang menerima data pasar, membentuk fitur kausal, menjalankan strategi deterministik, menilai risiko secara independen, menyimulasikan eksekusi secara realistis, dan merekam seluruh keputusan serta hasil. Setelah baseline tervalidasi, sistem AI dapat mengajukan hipotesis, meninjau kegagalan, dan mengusulkan perubahan yang diuji secara independen.

Pengguna adalah operator; bukan diharuskan mengelola puluhan bot atau server. Start, stop, replay, audit, dan laporan harus dapat dilakukan dari satu antarmuka lokal. Profit tidak dijanjikan. MVP selesai ketika software terbukti bekerja, bukan ketika suatu indikator terlihat menarik.

## 3. Scope dan non-goals

| Dimensi | V6 MVP | Setelah MVP |
|---|---|---|
| Instrumen | XAU/USD feed tunggal, definisi kontrak vendor eksplisit | EUR/USD, GBP/USD; BTC/USDT spot; lab memecoin Solana |
| Horizon | Tick bid/ask; M1 dan M5 closed bars; M15 konteks | Microstructure/order book dan latency research terpisah |
| Posisi | Long/flat virtual; proposal short simulasi setelah review terpisah | Short, margin dan leverage simulasi setelah model kontrak/risk disetujui |
| Eksekusi | Offline backtest, lalu paper lokal | Demo/forward paper dengan feed berizin; live bukan scope V6 |
| Platform | Python 3.13 x64 sebagai kandidat; Windows/Ubuntu sesuai engine | Rust kustom hanya jika profil performa membuktikan kebutuhan |
| Biaya | Rp0 biaya layanan baru | Pembelian data/hosting hanya dengan persetujuan owner |
| AI | Tidak berada pada jalur order/risk; tidak wajib untuk MVP | Prediction, agent research, champion/challenger |

Scalping di sini berarti horizon singkat dan evaluasi tick-aware, bukan klaim high-frequency trading institusional. XAU/USD OTC/CFD bergantung penyedia: jangan menganggap spot reference, CFD, gold futures, XAUT, PAXG, dan harga broker identik. Jangan menganggap tick volume sebagai volume pasar global. Tidak ada real order, kunci exchange berizin trading, wallet/signer, uang nyata, leverage nyata, atau deployment produksi. Tidak ada keputusan investasi dari dokumen ini.

## 4. Arsitektur logis

```text
Approved market data (file import first; later read-only quote feed)
             | immutable raw provenance + instrument metadata
             v
QuoteTick / Session Calendar / ClosedBar aggregation
             | verified dataset catalog (Parquet + DuckDB when justified)
             v
Deterministic feature pipeline ----> Strategy plugin (S0/S1/S2)
             |                         |
             |                         v
             |                   SignalProposal
             |                         v
             |              Independent risk supervisor
             |                         v
             +----------> ONE selected engine, simulated venue
                                       |
                               Fill / reject / no-fill
                                       v
                             Ledger + evidence journal
                                       v
                            Local CLI / dashboard

Separate research plane: AI models + agents -> hypothesis registry
 -> frozen evaluator -> human-approved strategy candidate -> versioned runtime
```

Engine yang dipilih bertanggung jawab pada event clock, matching/fill simulation, portfolio/accounting dan data replay sesuai dukungan terbukti. AzworxQuant memiliki boundary dan policy; jangan membuat simulator penuh kedua. Risk supervisor harus bisa memveto proposal sebelum order simulasi; kemampuan risk bawaan engine dipakai sebagai tambahan, bukan alasan melewati kebijakan. Jika engine tidak mampu memisahkan order route dari live venue, kandidat ditolak.

### 4.1 Kontrak inti (usulan schema V6)

- `InstrumentSpec`: market/venue/feed ID, symbol vendor, asset/product type, base/quote currency, price tick, quantity/lot step, multiplier, minimum size, session calendar/timezone, currency P&L, cost schedule version; provenance spesifikasi dan asumsi simulator eksplisit.
- `QuoteTick`: instrument ID, event UTC dengan presisi sumber, received UTC apabila tersedia (historical receipt bukan publication time), bid, ask, optional size/sequence, source, provenance/hash. Bid/ask positif, ask >= bid, source-specific tick semantics; timestamp sama dapat merupakan beberapa tick sah. Jangan dedup berdasarkan timestamp saja. Tidak menciptakan quote historis dari candle.
- `ClosedBar`: instrument, timeframe, price basis (bid/ask/mid), open/close UTC, available_at, OHLC, optional tick count/volume semantics, dataset ID. Agregasi M1/M5/M15 yang konsisten; higher timeframe hanya tersedia setelah close.
- `SignalProposal`: strategy/config/version, instrument, generated_at/as_of, direction, reason/feature snapshot, expiry. Bukan order.
- `RiskDecision`: decision ID, proposal ID, policy version, approved/rejected + reason, virtual quantity, bounds, expiry.
- `PaperExecutionEvent`: order ID, quote IDs, order/fill/reject/cancel type, event time, latency/slippage/cost version, quantity, price, ledger linkage. No live destination.
- `ExperimentManifest`: data snapshot and split, code/config/engine hashes, costs, seeds, strategy versions, trial registry, holdout policy, metrics and verdict.

Harga dan uang memakai representasi fixed point/Decimal. Bila engine/native package memiliki tipe numerik lain, lakukan verifikasi konversi, pembulatan, tick-size dan parity; jangan mengklaim exactness tanpa bukti. Semua event-time UTC; WIB hanya tampilan. Kalender market menangani weekend, libur, maintenance, sesi broker dan DST; jangan menyalin aturan crypto 24/7 atau mengharuskan semua menit berisi tick.

## 5. Data dan simulator

### 5.1 Jalur data utama

Kandidat pertama untuk percobaan file lokal adalah HistData Generic ASCII XAU/USD tick bid/ask: FAQ menyebut XAU/USD, M1 berbasis bid, bid/ask tersedia pada format tick tertentu. Periksa ketentuan penggunaan, hak penyimpanan/pemrosesan privat, provenance, timezone, dan data quality dari file yang diizinkan. Manual import satu sesi atau satu file kecil terlebih dahulu, bukan bulk crawler. Jangan gunakan FTP berbayar atau scraping tersembunyi. Dokumentasi format menyebut waktu sumber; validasi offset dan DST terhadap bukti aktual; jangan menebak.

Cadangan: Dukascopy Historical Data Export UI, atau ekspor tick dari terminal MT5/demo broker yang sah dan diizinkan. Situs Dukascopy menawarkan export gratis, tetapi hak otomatisasi/retensi harus diperiksa; jalur S3 requester-pays tidak dipakai. MT5 Python `copy_ticks_range` menyediakan bid/ask/UTC; package publik saat ini mencantumkan Windows x64 wheels, jadi bukan asumsi Linux. Jangan panggil `order_send` atau gunakan akun live. Broker, akses geografis, lisensi, simbol, data coverage dan biaya belum terbukti. Jangan terima syarat atas nama owner. Jangan menjalankan live/demo connector yang memiliki order route dalam MVP; gunakan file import atau read-only collector terisolasi tanpa kredensial trading.

Fallback engineering: synthetic quotes dengan label tegas + upstream sample yang benar-benar berizin. Synthetic boleh meluluskan wiring/engine fixture, tidak membuktikan performa ekonomi XAU/USD. Jika gold source belum tersedia, laporkan langkah owner yang tepat; pekerjaan fixture tidak harus berhenti. EUR/USD hanya kandidat pengujian engine terpisah; jangan mengganti market produksi/strategi tanpa keputusan manajemen.

### 5.2 Simulasi scalping

- Long masuk pada ask dan keluar pada bid (sesuai fill model); short simulasi kelak dibalik, tidak disertakan dalam baseline pertama. Tidak fill di mid atau close yang menghasilkan signal.
- Clock event-driven: quote yang tersedia setelah signal dan latency asumsi; gunakan spread aktual, komisi, ukuran, rounding, slippage konservatif, reject/no-fill dan biaya lain yang relevan. Model asumsi dan coverage disimpan, bukan disebut execution venue nyata.
- Tick bid/ask tidak otomatis membuktikan depth atau kemampuan fill; no invented queue/liquidity. Size dibatasi atau asumsi fill dicatat; stop gap tidak diasumsikan selalu tepat di stop price.
- M1/M5 bar-only boleh untuk smoke test fitur, bukan bukti execution-quality scalping. Jangan menggabungkan data antarbasis harga/feed tanpa alasan dan validasi.

## 6. Strategi dan evaluasi

| ID | Kandidat | Tujuan |
|---|---|---|
| S0 | Cash/no trade | kontrol accounting dan pembanding nol eksposur |
| S1 | Satu EMA-cross atau trend-following sederhana | vertical slice dan parity; parameter tetap sebelum test |
| S2 | Breakout/market-structure sederhana | eksperimen sesudah S1 |
| S3 | ICT/SMC kausal: BOS/CHoCH, liquidity sweep, FVG | eksperimen setelah causal tests |

Tidak ada klaim strategi menguntungkan. Smart Money Concepts upstream menggunakan candle sebelum dan sesudah untuk swing; jika direuse, wajib menunda konfirmasi hingga candle masa depan benar-benar tersedia, memperbaiki indikator nonkausal atau menolaknya. Prefix invariance: hasil sampai waktu t tidak berubah karena append data sesudah t. Hindari centered rolling, repainting, label leakage, entry pada candle pemicu yang belum selesai dan look-ahead kalender.

Preregister baseline, parameter, biaya, session scope dan split kronologis sebelum hasil. Minimum engineering smoke satu sesi terverifikasi; target riset awal beberapa bulan dan beberapa regime (sufficient history ditentukan sebelum eksperimen). Train/validation/final holdout terpisah, walk-forward; purge/embargo jika label/holding period overlap; holdout tidak digunakan memilih strategi. Catat trial gagal dan semua parameter. Bandingkan S0/S1, net P&L, turnover, expectancy, trade count, drawdown, cost stress (spread/slippage/latency), exposure dan regime robustness. Jika sample tidak cukup, hasil INCONCLUSIVE; jangan mengubah evaluator untuk menaikkan win rate.

## 7. Risk dan operasional

Risk policy deterministik, fail-closed, versioned, di luar AI. Limit virtual position, per-trade risk, max notional/exposure, daily loss, drawdown, open positions, rate of orders, spread/stale quote, trading sessions, cooldown, and kill switch; nilai numerik final dipilih pada risk gate sesuai instrument spec, tidak menggunakan lot/margin default broker secara diam-diam. Semua limit fail-closed jika belum dikonfigurasi. Sizing dihitung dari virtual equity, risk distance, multiplier dan tick rounding; bila kontrak atau biaya tak diketahui, jangan simulasikan posisi dengan klaim realistis. Stop/TP diuji pada bid/ask yang sesuai. Tidak ada auto rearm setelah error; operator reconcile dan rearm eksplisit. Ledger idempotent, atomic commit, duplicate order/fill tests, crash/restart, order lifecycle, virtual balance parity. Stop menghalangi proposal/order baru; state existing virtual exposure harus tetap terlihat.

## 8. AI dan self-evolving system

Sesudah vertical slice dan evaluator terkunci:
- Prediction lab: Kronos, Chronos, TimesFM 2.5 kandidat setelah audit code, weight, data license, provenance dan kebutuhan resource. Bandingkan baseline non-AI, calibration, latency dan nilai tambahan setelah biaya; TimesFM 3 bukan approval produksi.
- Research lab: Qlib, RD-Agent untuk eksperimen offline, tidak menerima broker credential; TradingAgents/FinRobot/FinGPT/ai-hedge-fund hanya pattern sampai manfaat terbukti. Agent tidak boleh mengubah active risk/holdout/permissions, mengirim order atau mengaktifkan strategi sendiri.
- Learning: prediction ledger sebelum outcome, experience replay, blind reflection, Museum of Failures, Knowledge DNA, contradiction log, candidate registry, champion/challenger, human approval, rollback. Markdown/Obsidian terlebih dulu; Graphify/graph retrieval diuji dibanding text/SQL sederhana. Tidak ada klaim AI benar-benar belajar sampai evidence terukur.

## 9. UX MVP

Prioritaskan CLI yang bekerja: `doctor`, `import`, `backtest`, `report`, `paper start/stop/status`, `replay` (nama perintah usulan; tidak mengklaim tersedia). Dashboard lokal setelah vertical slice: chart bid/mid yang dilabeli, feed age, signal/reject reasons, simulated order/fill journal, virtual equity, risk state, session, dataset/engine version, export report. FastAPI/React/Lightweight Charts kandidat, satu service lokal; read-only default, operasi kontrol jelas. Tidak ada fake live data, profit chart fabrikasi, publikasi atau endpoint terbuka. Start/stop/recovery harus bisa dilakukan tanpa memahami internals engine.

## 10. Requirements dan Definition of Done

| ID | P | Bukti |
|---|---|---|
| V6-R01 | P0 | Satu engine dipilih dengan pinned version, source/license audit dan upstream example berjalan |
| V6-R02 | P0 | File tick yang sah, provenance, timezone/spread/spec, data-quality report |
| V6-R03 | P0 | Tick-to-M1/M5/M15 dan prefix-invariance tests |
| V6-R04 | P0 | S0/S1 event-driven backtest, spread/latency/fees, no-live-path tests |
| V6-R05 | P0 | Independent risk, fail-closed, order lifecycle dan ledger parity/restart |
| V6-R06 | P0 | Deterministic run, report dan reproducible local startup |
| V6-R07 | P1 | Dashboard control, forward paper dan recovery pada feed berizin |
| V6-R08 | P1 | OOS strategy evaluation dengan verdict PASS/FAIL/INCONCLUSIVE |
| V6-R09 | P2 | AI model/agent/learning improvement measured vs baseline |
| V6-R10 | P2 | Market expansion isolated with separate specs, data/venue/security gates |

MVP technical PASS jika R01-R06 tervalidasi termasuk data nyata yang berizin. Synthetic-only slice merupakan ENGINEERING SMOKE PASS, bukan MVP atau profitability PASS. Forward paper memerlukan feed yang sah dan pemisahan execution path. Economic verdict terpisah; tidak ada automatic live promotion. Data rights/access, biaya, project license, provider changes yang material, penggunaan short/leverage simulasi, dan deployment tetap owner decisions.

## 11. Migrasi dari V5

Buat `feature/v6-integration-mvp` dari verified V5 feature head terbaru setelah reconcile; draft PR #1 jangan disentuh. Jangan force push, reset atau merge V5 ke main. Jika branch sudah ada, lanjutkan tanpa menduplikasi. Pertahankan dokumen historis; simpan V6 docs di `docs/v6/` dan ADR yang menjelaskan precedence hanya pada branch V6. Update AGENTS.md branch V6 agar tidak kontradiktif dengan scope baru, sambil menyimpan paper-only invariants. Jangan mengubah strategi/fill lama yang belum ada seakan sudah berjalan.

| V5 asset | Disposition |
|---|---|
| Config fail-closed, offline doctor, CI | Reuse invariant; schema V6 baru dengan tests |
| MarketBar BTC/USDT hourly | Legacy contract; jangan dilonggarkan paksa untuk quotes XAU |
| RawStore, checksum, atomic publication | Reuse setelah benchmark/format/security review |
| Archive journal, manifest, replay | Reuse pattern; adapt to session/tick semantics, no crypto-only gap logic |
| DuckDB 1.4.4 + Parquet | Exact prior limited approval not automatic V6 adoption; reuse if new workload/risks validated |
| Indodax, Binance Vision | Legacy historical adapters; not required for gold MVP |
| Streaming recovery | Preserve inactive; simplify only if needed, not on critical path |
| Research register, reports, security scanner | Carry over audit evidence; re-review new dependencies |
| V5 fixture tests | Preserve offline regression, keep legacy data distinct |

## 12. Upstream verification notes (desk review)

- [NautilusTrader](https://github.com/nautechsystems/nautilus_trader): Rust core/Python, LGPL-3.0; transition v1/v2 documented. [Releases](https://github.com/nautechsystems/nautilus_trader/releases) and [FX quote tick tutorial](https://nautilustrader.io/docs/latest/getting_started/backtest_high_level/) show candidate API, not XAU compatibility or approved release. Tutorial uses v2 RC; do not implicitly install prerelease. Check exact release, wheel, API, transitive deps and source notices (MPL components if relevant).
- [LEAN](https://github.com/QuantConnect/Lean): Apache-2.0 alternative, C#/Python. Test local execution, hardware/Docker burden and XAU instrument support only if first engine fails; cloud/data entitlements separate.
- [HistData FAQ](https://www.histdata.com/f-a-q/), [data formats](https://www.histdata.com/f-a-q/data-files-detailed-specification/), [free download](https://www.histdata.com/download-free-forex-data/): XAU/USD and generic tick bid/ask documented; no permission determination made.
- [Dukascopy export](https://www.dukascopy.com/swiss/english/marketwatch/historical/), [requester-pays S3 documentation](https://wiki.dukascopy.com/en/development/data-export): free UI export candidate, bulk automation and usage rights not approved; S3 costs excluded.
- [MetaTrader 5 Python tick docs](https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py), [PyPI](https://pypi.org/project/metatrader5/): terminal read API and Windows wheel candidate; rights and safe broker configuration not verified.
- [SMC code](https://github.com/joshyattridge/smart-money-concepts/blob/master/smartmoneyconcepts/smc.py), [MIT license](https://github.com/joshyattridge/smart-money-concepts/blob/master/LICENSE): swing computation uses future candles, causal adaptation required.
- [Freqtrade](https://github.com/freqtrade/freqtrade), [license](https://github.com/freqtrade/freqtrade/blob/develop/LICENSE): crypto bot and GPL family; use separate benchmark, not copied into private core without review.
- [Hummingbot](https://github.com/hummingbot/hummingbot): Apache-2.0 framework focused crypto, future lab; no forex engine assumption.

All sources reviewed as of 7 Dec 2026. No repo cloned, dependency installed, data downloaded, benchmark executed, or production/live capability approved in this planning task. Exact upstream versions, license obligations at pinned revisions, user hardware, feed terms and provider eligibility remain unverified. See companion plan for decision gates.
