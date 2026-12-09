# AZWORXQUANT V6 — Laporan Implementasi Mission 01

**7 Desember 2026 · [Draft PR #2](https://github.com/muhammadfahrulazwar/azworxquant/pull/2)**

Agregasi M1, M5, dan M15 serta strategi S0/S1 berhasil dijalankan dengan NautilusTrader 1.231.0 pada fixture XAU/USD. S1 menghasilkan dua fill simulasi, saldo akhir USD 9.999,86, dan P&L bersih −USD 0,14. Validasi harga pasar belum berjalan karena tidak ada file tick dengan izin dan provenance yang dapat diperiksa. Audit juga menemukan kerentanan pada dependensi yang dipin oleh engine.

## Revisi dan cakupan

| Item | Bukti |
| --- | --- |
| Branch | `feature/v6-integration-mvp` |
| Baseline V6 | [`3fc4486dbbdcc0c86dbb27e71f4a1fac8b1004ba`](https://github.com/muhammadfahrulazwar/azworxquant/commit/3fc4486dbbdcc0c86dbb27e71f4a1fac8b1004ba) |
| Implementasi Mission 01 | [`479caf6d09069834a54d31954333406dc6d5e559`](https://github.com/muhammadfahrulazwar/azworxquant/commit/479caf6d09069834a54d31954333406dc6d5e559) |
| Baseline V5 yang diwarisi | [`1db6e5a02978edcee084ba8ae9d378a048cce0e8`](https://github.com/muhammadfahrulazwar/azworxquant/commit/1db6e5a02978edcee084ba8ae9d378a048cce0e8), [Draft PR #1](https://github.com/muhammadfahrulazwar/azworxquant/pull/1) |
| Revisi laporan | Commit dokumentasi terpisah. SHA tercantum pada URL permanen laporan. |

Akses Git langsung ke repositori privat meminta autentikasi yang tidak tersedia pada shell. Snapshot baseline dimaterialisasi dari GitHub dan 82 blob diverifikasi terhadap SHA di tree commit. Push dilakukan sebagai pembaruan fast-forward branch V6 melalui GitHub. Selisih implementasi terhadap baseline berisi sembilan file V6. Tidak ada perubahan pada PR #1, branch V5, `main`, atau `develop`. Pengujian menggunakan simulasi offline tanpa kredensial trading, transaksi uang nyata, layanan berbayar, atau deployment.

## Implementasi

| Perubahan | Perilaku yang diuji |
| --- | --- |
| `azworxquant/v6/candles.py` | Agregasi OHLC berbasis bid, batas UTC `[open, close)`, identitas sumber SHA-256, hitungan tick, dan `available_at` pada quote pertama yang mengonfirmasi penutupan. Tick dengan waktu sama tetap dihitung sesuai urutan. Interval kosong dilewati dan bucket terakhir yang belum dikonfirmasi tidak dipublikasikan. Kelengkapan candle awal tetap bergantung pada cakupan capture. |
| `azworxquant/v6/scalping.py` | S0 memegang kas. S1 memakai crossover EMA(2, 4) atas bid close M1 setelah empat bar. Entry meminta konteks M5 dan M15 tertutup yang masih berlaku dengan close masing-masing minimal sebesar open M15. Exit terjadi pada crossover turun, stop, batas waktu pegang, atau halt risiko. EMA diinisialisasi ulang setelah candle muncul terlalu terlambat. |
| `azworxquant/v6/backtest.py` | Satu venue sintetis CASH tanpa pinjaman, posisi long/flat, pencocokan market order dan komisi dari NautilusTrader, serta pengecekan independen atas harga fill, kuantitas, waktu, kas, dan posisi akhir. Jejak JSON memuat alasan sinyal, penolakan, sumber quote, fill dan hasil. Quote terakhir hanya dipakai untuk valuasi jika masih ada posisi. |
| `fixtures/synthetic_xauusd_mission01.csv` | Fixture buatan lokal. Satu hari UTC, 128 tick, mencakup interval 5 Januari 2026 14:00:00–14:31:59,900 UTC. Ukuran sintetis satu troy ounce per sisi, tanpa informasi depth atau antrean. |
| `tests/test_v6_mission01.py` dan workflow V6 | Sepuluh pengujian baru mencakup batas candle, timestamp kembar, prefix invariance, kontrol kas, replay berulang, penolakan mode live, kill switch, pelebaran spread, kedaluwarsa sinyal dan eksekusi setelah lompatan harga. |
| `requirements-v6-engine-candidate.txt`, `docs/v6/upstream-lock.json` dan `docs/v6/README.md` | Hash wheel Linux CPython 3.12 dan 3.13, status dependensi berdasarkan audit, dan perintah menjalankan ulang fixture. |

### Biaya, waktu dan risiko

Harga masuk memakai ask plus USD 0,01 dan keluar memakai bid minus USD 0,01. Selisih bid/ask berjumlah USD 0,20 pada dua tick yang menjadi fill. Nautilus memakai slippage satu tick secara deterministik, seed 42, dan komisi tetap USD 0,25 per fill untuk order 1 oz. Adapter baru mengirim order pada quote pertama yang tiba setidaknya 100 ms setelah sinyal. Latensi asli venue diset nol agar waktu tunggu tidak dihitung dua kali. Sinyal masuk berlaku kurang dari 3 detik sejak terbentuk dan spread diperiksa pada quote pengajuan. Gap dapat memperlambat eksekusi dan memperbesar kerugian relatif terhadap stop.

Kebijakan independen membatasi satu posisi 1 oz dan satu order aktif, notional entry maksimum USD 2.500, spread entry maksimum USD 0,40, serta estimasi risiko per transaksi USD 2,00. Stop dipicu bid USD 1,00 di bawah harga fill, batas pegang empat menit, cooldown satu menit setelah exit, dan maksimum empat entry per sesi fixture. Kerugian sesi USD 5,00 dan drawdown USD 6,00 memicu halt yang bertahan selama replay. Valuasi posisi terbuka memakai bid dikurangi estimasi slippage dan biaya keluar. Kill switch menghalangi entry baru. Penolakan atau pembatalan order oleh engine menghentikan pengajuan berikutnya dan mempertahankan posisi aktual agar terlihat. Ambang risiko merupakan asumsi teknik yang dipilih untuk Mission 01. Stop dan ambang halt tidak menjamin batas hasil aktual ketika quote melompat.

## Hasil yang dijalankan

### Baseline dan contoh upstream

- `python -m azworxquant.v6.smoke` selesai sukses. BUY pada USD 2.000,70 dan SELL pada USD 2.002,00, masing-masing 1 oz dan biaya USD 0,25. Perhitungan independen `10000 + 2002.00 - 2000.70 - 0.50 = 10000.80` cocok dengan engine. SHA-256 replay `f3345e6f677c754471087f7566bd7bbda51d7e8a57812d3bdd26920d7f1f2adb`.
- Contoh quickstart FX upstream dengan bar sintetis berhasil dijalankan setelah adaptasi CASH/long-flat yang sudah ada di proyek. `python tools/v6_upstream_example.py /tmp/aq-v6-upstream/quickstart.py` keluar dengan kode 0. Git blob sumber `38462a654326d143415136a245fe123582da1c48`, SHA-256 versi adaptasi `cc8135f4b890a9708e58c871b20f6b71c56cc542a9d06ec8c44de5405f3c535c`. Hanya file referensi pada revisi yang dipin diunduh ke luar repo. Contoh quote TrueFX tidak digunakan karena izin sampelnya belum diperiksa. [Sumber quickstart](https://github.com/nautechsystems/nautilus_trader/blob/27a8e54e7ac3c57d6cbf8891f0283dfbaee97317/docs/getting_started/quickstart.py).

### Backtest Mission 01

`AQ_MODE=paper python -m azworxquant.v6.backtest` selesai sukses dan menjalankan setiap strategi dua kali. Kedua pengulangan identik untuk setiap strategi. Kedua strategi melihat 128 tick, 31 candle M1, 6 candle M5, dan 2 candle M15. SHA-256 fixture `d84d6739002f58b4a38473b7f02a6d2853a935ed5148422d0a71e79d9aa37f80`.

| Strategi | Fill | Kas dan ekuitas akhir | P&L neto | Drawdown maksimum | Posisi akhir |
| --- | ---: | ---: | ---: | ---: | --- |
| S0 | 0 | USD 10.000,00 | USD 0,00 | USD 0,00 | Flat |
| S1 | 2 | USD 9.999,86 | −USD 0,14 | USD 0,72 | Flat |

| Fill S1 | Sinyal (UTC) | Fill (UTC) | Quote dan harga |
| --- | --- | --- | --- |
| BUY | 14:23:00,000 | 14:23:00,150 | Ask USD 2.001,56 + USD 0,01 = USD 2.001,57 |
| SELL karena batas pegang | 14:27:00,150 | 14:27:59,900 | Bid USD 2.001,94 − USD 0,01 = USD 2.001,93 |

Perhitungan independen S1 `10000 - 2001.57 + 2001.93 - 2 × 0.25 = 9999.86` cocok dengan saldo engine. Uji skenario spread USD 0,60, kill switch dan sinyal kedaluwarsa sama-sama menghasilkan nol fill. Pada skenario lompatan harga, exit terjadi di USD 1.990,99, kas akhir USD 9.988,92, dan halt risiko tetap aktif.

| Bukti hash SHA-256 | Nilai |
| --- | --- |
| S0 replay | `1a8048400f68da1cbb0d9afb27b10c65f29a2080ac4924d2a177bffe6dad6061` |
| S1 replay | `37abb5fd4eedf1d6cff1dbf62bfaadd81d9bbc350a893f4af176d07e949a1eb1` |
| Stdout gabungan backtest | `cc58b821066357d7e1953baac0b3de6c4673b762fe3bb1fed7d473ee72c55b86` |

## Pengujian dan regresi

| Bukti | Hasil |
| --- | --- |
| Baseline lokal, Linux x86_64, glibc 2.41, CPython 3.12.16 | 82/82 tes lulus dengan kandidat V5 terpasang. `python -m azworxquant doctor` melaporkan paper/offline. Replay BTC/IDR tetap 8 bar dengan SHA-256 `633af83db0233b4a13894ecea4bb8d0287320822412ac7a720542f1dd9025ea8`. |
| Mission 01 lokal, venv dengan kandidat V5 dan V6 | `AQ_REQUIRE_CANDIDATES=1 AQ_REQUIRE_V6_ENGINE=1 python -m unittest discover -s tests -q` lulus 92/92. Log SHA-256 `d370e5d430b96e89115da13821ba3dab48ab2ec8156dcd6bde5b3050fa726b74`. |
| Mission 01 lokal tanpa paket kandidat | 85 lulus, 7 skip dari total 92. |
| Mode | `AQ_MODE=live python -m azworxquant.v6.backtest` gagal dengan `paper mode required` sebelum engine dimuat. CLI juga menolak operasi socket Python melalui audit hook. Isolasi native-code tetap bergantung pada lingkungan. |
| CI baseline | [V6 candidate #47789396904](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47789396904) sukses. [Foundation #47789396880](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47789396880) sukses. |
| CI Mission 01 | [V6 candidate #47791078606](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47791078606) sukses 1/1 pada Linux CPython 3.13, termasuk suite V6, replay S0/S1 dan penolakan mode live pada smoke baseline. [Foundation #47791078644](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47791078644) sukses 9/9 pada regresi Linux/Windows CPython 3.12/3.13 serta job keamanan paket V5. |

## Audit dependensi dan lisensi

- NautilusTrader 1.231.0 berasal dari tag `v1.231.0`, revisi `27a8e54e7ac3c57d6cbf8891f0283dfbaee97317`. SHA-256 wheel CPython 3.12 Linux yang diunduh cocok dengan PyPI, `8c438e95c275a13df0c0ddb7012c462708b5e99ff3612e36a1b7bd49ab39c216`. Hash CPython 3.13 cocok dengan metadata PyPI dan pin CI, `429ea61c33a32cd8498d39e0ea95ebaa12b8dbfc25c71fbaba845f2b05e8ab91`. Kandidat memerlukan Python ≥3.12 dan <3.15. Wheel Linux x86_64 yang diuji mensyaratkan glibc ≥2.35. Windows V6 belum diuji di misi ini. [PyPI](https://pypi.org/project/nautilus-trader/1.231.0/).
- Metadata engine menyatakan LGPL-3.0-or-later dan file LICENSE pada revisi tersebut berisi LGPL v3. Wheel maupun kode upstream tidak dibundel ke repo. Status notice, lisensi dan SBOM library native serta kewajiban distribusi masih perlu diperiksa sebelum distribusi. LEAN tetap cadangan dan tidak dijalankan karena engine utama lulus pengujian fixture. Seri 1.x memasuki transisi ke API v2 dan migrasi belum diuji. [Lisensi upstream](https://github.com/nautechsystems/nautilus_trader/blob/27a8e54e7ac3c57d6cbf8891f0283dfbaee97317/LICENSE) · [Rilis upstream](https://github.com/nautechsystems/nautilus_trader/releases/tag/v1.231.0).
- `pip check` lulus. Paket yang terpasang untuk engine tercantum di bawah. Metadata versi yang di-resolve di mesin ini tidak menjamin CI berikutnya akan memilih seluruh versi transitive yang sama. Attestation wheel serta isi native belum diverifikasi secara independen. Pandas 3.1.2 memunculkan peringatan deprekasi `Timestamp.utcnow` dari engine. Pengujian tetap lulus.
- OSV diperiksa untuk 14 paket engine. Dua ID merujuk satu kerentanan tingkat tinggi, CVE-2026-104851 pada `fsspec==2026.2.0`. Perbaikan tersedia pada `2026.6.0`, sedangkan NautilusTrader 1.231.0 mewajibkan `2026.2.0`. Jalur fixture memakai parser CSV standar dan quote di memori, tanpa memakai reference filesystem atau katalog eksternal. Jalur data eksternal dan adopsi engine tetap tertahan sampai ada kombinasi versi yang kompatibel dan diaudit ulang. SHA-256 respons OSV `ed5e0d83ab2678110f550bb90fefc0bafb3dce162702b7f0864ca0b478424b42`. [Advisory GitHub](https://github.com/advisories/GHSA-27vj-qcqg-25rc) · [OSV](https://osv.dev/vulnerability/PYSEC-2026-4217).

| Paket | Versi dan lisensi menurut metadata wheel |
| --- | --- |
| NautilusTrader, portion | 1.231.0, 2.6.3 · LGPL-3.0-or-later |
| click, fsspec, msgspec, pandas, python-dateutil | 8.5.1, 2026.2.0, 0.23.0, 3.1.2, 4.0.0 · BSD-3-Clause |
| numpy | 2.5.5 · BSD-3-Clause, 0BSD, MIT, Zlib, CC0-1.0 |
| pyarrow, sortedcontainers, tzdata | 26.0.1, 2.4.0, 2026.6 · Apache-2.0 |
| pytz, uvloop | 2026.6, 0.22.1 · MIT |
| tqdm | 4.70.1 · MPL-2.0 dan MIT |

## Data historis XAU/USD

| Kandidat | Bukti dan keputusan |
| --- | --- |
| HistData Generic ASCII tick | FAQ resmi mencantumkan XAU/USD. Spesifikasi tick mendokumentasikan bid/ask, presisi milidetik, serta EST tetap UTC−05:00 tanpa DST. Halaman publik menyebut penggunaan untuk backtesting, tetapi hak retensi dan pemrosesan pada lingkungan ini serta identitas feed untuk file spesifik belum terverifikasi. [FAQ](https://www.histdata.com/f-a-q/) · [Spesifikasi format](https://www.histdata.com/f-a-q/data-files-detailed-specification/). |
| Dukascopy Historical Data Export | Dokumentasi menawarkan ekspor tick. Ketentuan publik membatasi unduhan pada penggunaan pribadi nonkomersial dan akses otomatis memerlukan izin tertulis. Hak pemrosesan dan penyimpanan untuk alur ini belum terverifikasi. [Ekspor historis](https://www.dukascopy.com/swiss/english/marketwatch/historical/) · [Ketentuan](https://www.dukascopy.com/swiss/english/legal-pages/terms-of-use/). |
| File ekspor MT5 yang sah | Dokumentasi API menyebut tick dengan waktu UTC. Tidak ada file yang disertakan dan hak pemakaian, provenance, serta spesifikasi XAU/USD broker belum terverifikasi. [Referensi MQL5](https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py). |

Total unduhan data pasar nyata dan tick nyata yang diterima adalah **0**. Tidak ada manifest dataset historis, statistik spread pasar, atau tanggal cakupan pasar yang dapat dilaporkan. Untuk membuka validasi, diperlukan satu file sesi berizin yang disertai bukti izin pemrosesan/retensi, penerbit dan identitas feed, tanggal dan cara akuisisi, checksum file, timezone, cakupan serta spesifikasi instrumen. File mentah harus berada di luar repo.

## Putusan kesiapan

| Gate | Putusan |
| --- | --- |
| V6-G0, smoke operasional engine | **PASS untuk fixture.** Instalasi, contoh upstream, XAU/USD, replay dan akuntansi sudah dijalankan. Persetujuan adopsi engine yang lebih luas **BLOCKED** oleh temuan dependensi dan audit native yang belum selesai. |
| V6-G1, data nyata | **BLOCKED.** Belum ada tick berizin dengan provenance yang dapat diverifikasi. Kalender sesi broker, semantik kontrak, kualitas feed, dan biaya riil belum dikalibrasi. |
| V6-G2, vertical slice | **PASS untuk fixture satu sesi.** Gate penuh masih terbuka untuk ledger persisten, restart dan rekonsiliasi, serta pengujian cost stress pada data berizin. Replay ulang memulai run baru dari fixture. |
| MVP dan hasil ekonomi | **MVP belum siap, hasil ekonomi INCONCLUSIVE.** Satu lintasan sintetis menguji perilaku perangkat lunak. Belum ada split kronologis, holdout, atau sampel multi-rezim. |

Perintah instalasi ber-wheel dan reproduksi tersedia di [panduan V6](../v6/README.md). Untuk membuka gate penuh, verifikasi file berizin dan kombinasi engine/dependensi yang sudah diperbaiki, lalu jalankan pilot satu sesi dengan manifest dan rekonsiliasi sebelum evaluasi historis yang lebih luas.
