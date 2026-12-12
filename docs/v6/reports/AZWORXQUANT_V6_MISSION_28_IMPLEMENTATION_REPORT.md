# AZWORXQUANT V6.1 — Laporan implementasi Mission 28

## Status dan pengiriman

Baseline `main` cocok dengan `0bad8a06adbe778baf18414a26ae1d4b34b97ad8`. Implementasi dikirim di cabang `feature/v6-research-mvp-completion`. Satu [draft PR #4](https://github.com/muhammadfahrulazwar/azworxquant/pull/4) menargetkan `develop`. Cabang lama, PR #1, workspace privat, dan `uv.lock` dipertahankan. Status produk tetap **Research Preview**, dengan alur riset sintetis yang dapat dijalankan dan penerimaan pasar nyata yang masih terbuka.

## Implementasi

- **Gateway.** Provider Settings → Advanced Settings mendukung `reasoning_effort` opsional. Default menyerahkan keputusan ke gateway. Broker memeriksa kecocokan opsi dengan profil sebelum reservasi. Prompt pemilihan dipersingkat dan kontrak JSON, batas request, token dan biaya tetap berlaku. Uji Edge menjalankan ketujuh peran dengan transport terkendali, menyelesaikan siklus serta memeriksa proposal dan rekonsiliasi token. Rute `azworxquant` tetap dikelola 9Router.
- **Orchestrator.** Pola umpan balik proposal dari RD-Agent diterapkan pada alur lokal. Siklus berikutnya memverifikasi ulang trial development dari batch tersegel dan membandingkannya dengan checkpoint refleksi. Proposer menerima parameter, P&L development dan jumlah perdagangan selesai sebagai bukti yang bisa dikutip. Kandidat yang sudah diuji dikeluarkan dari grid. Uji dua siklus memeriksa masuknya bukti dan eksklusi kandidat. Perspektif AI Evaluator dan ReflectionArchivist masih dibuat pada tahap Council. Evaluasi numerik dan refleksi sesudah eksperimen tetap dijalankan kode lokal.
- **Benchmark.** CLI sekarang menyimpan jurnal SQLite dan ringkasan statistik multi-horizon. Strategy Research Lab menampilkan ranking walk-forward, drawdown, turnover dan stres biaya. Forecasting Lab memakai origin yang sama untuk Chronos dan baseline. Uji Edge menunggu hasil sesuai anggaran runtime batch.
- **CPI.** Akuisisi Windows menyimpan baseline BLS 9 Desember 2026 pukul `08:26:35.792834 UTC`, dengan 34 observasi dan hash respons `da6119dd97e5988d3b4221be524aa5e8f3111a657f78c0c9913031ee68fa48a1`. Permintaan kalender lokal menerima HTTP 403. Poll mengembalikan `official_schedule_unavailable` dengan nol request. Jalur baru menerima HTML asli kalender resmi yang ditinjau operator, memeriksa SHA-256, ukuran dan isi, lalu mencatat waktu import lokal. Uji fixture memeriksa cutoff dan poll sebelum rilis tanpa request. CPI November dijadwalkan **10 Desember 2026 pukul 20.30 WIB**. [Jadwal resmi BLS](https://www.bls.gov/schedule/news_release/cpi.htm)

## Benchmark sintetis

Batch `803ff945c9a3d5742763cf8a5a1cfc4b05498a92e1816496b9e2698850ef0d7b` menghasilkan **93 trial**. Tabel menunjukkan skenario dasar pada fold validasi eksploratori berpasangan. Spread lebar dan biaya tinggi membuat strategi tetap flat pada fixture ini. Sensitivitas slippage menambahkan biaya pada jalur fill yang sama.

| Strategi | P&L bersih (USD) | Drawdown (USD) | Perdagangan selesai | Turnover (USD) |
| --- | ---: | ---: | ---: | ---: |
| S0 | 0.00 | 0.00 | 0 | 0.00 |
| S1 | -1.41 | 1.74 | 2 | 10020.08 |
| S2 | -6.04 | 3.28 | 6 | 24055.80 |
| S3 | -6.85 | 4.17 | 8 | 32114.81 |

Inference CPU Chronos-Bolt Tiny dijalankan ulang pada WSL di lingkungan terisolasi. Kode terpin `e92ce1f306e69c4a2f734057178dc33b7d11e218` dan bobot terpin `a0e552de83495b5c28c14c71c374f3e33280b340`. Benchmark memvalidasi **57 origin yang sama** dengan horizon satu menit. [Sumber Chronos](https://github.com/amazon-science/chronos-forecasting/tree/e92ce1f306e69c4a2f734057178dc33b7d11e218)

| Model | MAE (USD) | RMSE (USD) |
| --- | ---: | ---: |
| Last close | 0.15000 | 0.15000 |
| Moving average | 0.30307 | 0.34756 |
| Chronos-Bolt Tiny | 0.12613 | 0.14566 |

Benchmark statistik terpisah memakai 30 origin bersama per horizon pada trend, sideways, volatility, regime shift, dan gaps. MAE last close / moving average sebesar **0.51367 / 0.61411** (1 menit), **0.37767 / 0.62256** (2 menit), dan **0.59233 / 0.70833** (4 menit). Hasil tersebut berlaku untuk development sintetis.

SHA-256 artefak inference `d2f5fa21acbf3aaf70c31b44102d54c78625ed4a5b27f6d34eadfb7261b41468`. SHA-256 ringkasan benchmark `afbce14029ee0336757d04c0b212da6fcab5fcbdbaa244e3ed4081c2b7955bee`. Reproduksi dengan [lingkungan Chronos terpin](../MISSION_22_RUNBOOK.md) dan workspace di luar checkout.

```sh
python -m tools.run_mission22_chronos --source /path/to/chronos-source --model /path/to/chronos-model --output /path/to/private/chronos.json
python -m tools.run_mission26_benchmarks --workspace /path/to/new-private-benchmark --chronos /path/to/private/chronos.json
```

## Verifikasi dan upstream

- Regresi awal pada tahap Gateway menjalankan 349 tes di tiap platform. Windows Python 3.13 mencatat **324 lulus, 25 skip**. WSL Ubuntu 24.04 Python 3.12 mencatat **297 lulus, 52 skip**. Suite terfokus pada perubahan utama mencatat **22 lulus, 1 skip** di tiap platform. Regresi penuh Windows dengan Edge dan artefak Chronos menghasilkan **338 lulus, 13 skip** dari 351 tes. SHA-256 log `474266f28fc7e9f77712cdbc4260c6f071f2151b9313e710de915f8f711568a9`.
- CI mesin menjalankan quickstart FX upstream yang diadaptasi ke CASH/long-flat, **21 tes RC10**, dan paritas V1/RC10 pada **7 skenario fixture**. Bukti tersebut menggunakan wheel referensi, dengan admisi native sebagai syarat terpisah. [CI mesin](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48261386703)
- CI PR commit Gateway `8bdfc56` lulus. Run push commit yang sama mengalami timeout browser Windows 3.12. Batas tunggu lama 18 detik berada di bawah anggaran batch 20 detik. Uji strategi kini menunggu status selesai dengan batas 30 detik. Uji browser Orchestrator juga diselaraskan dengan anggaran sesi 25 detik setelah timeout pada [CI push Windows 3.13](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48262598546/job/148159968060). Status revisi terbaru tercantum di tab Checks. [CI PR Gateway](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48260887038) · [CI push Gateway](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48260821525) · [Checks PR #4](https://github.com/muhammadfahrulazwar/azworxquant/pull/4/checks)
- Matriks membedakan integrasi executable, adaptasi, kandidat terisolasi, referensi, dan komponen tertunda. Tidak ada dependency upstream baru. TradingAgents dan Vibe-Trading tetap referensi. Hasil lanjutan untuk kandidat tersebut dicatat pada bagian integrasi di bawah. [Matriks integrasi](../OPEN_SOURCE_COMPONENT_INVENTORY.md)

## Penerimaan tersisa

1. **Provider nyata.** Operator mengizinkan satu siklus, tujuh request, 16.384 token, hanya bukti sintetis dan biaya nol. OpenCode membatasi chat gratis pada klien OpenCode. Alternatif `openrouter/free` memiliki tarif prompt dan completion nol pada katalog API dan mendukung pemilihan otomatis. Preflight lokal menemukan nol koneksi OpenRouter aktif di 9Router. Inference masih nol dan pengukuran biaya aktual menunggu koneksi yang sah. Pengaturan opsional **Require provider cost receipt** memerlukan bukti angka biaya dari respons; field `usage.cost` USD diproses secara Decimal dan nilai positif sub-nano tetap dianggap biaya. [OpenCode](https://opencode.ai/docs/console/models/) · [OpenRouter Free Models Router](https://openrouter.ai/openrouter/free)
2. **CPI November.** Impor HTML resmi yang telah diperiksa ke workspace baseline yang sama dengan `python -m tools.run_mission23_macro import-calendar --workspace <workspace> --calendar-file <html> --calendar-sha256 <sha256>`. Dalam jendela mulai 20.30 WIB selama 30 menit, jalankan `python -m tools.run_mission25_cpi --workspace <workspace> --period 2026-11-01`. Nilai rilis dan waktu pertama teramati belum tersedia pada 9 Desember. [Runbook CPI](../MISSION_25_RUNBOOK.md)
3. **RC10 native dan data pasar.** Batas usia RC10 native terbuka **10 Desember 2026 pukul 10.08.15 WIB**. Jalankan build terisolasi dan tinjau buktinya setelah ambang waktu. Replay historis juga memerlukan keputusan owner dan bukti akses-retensi per sumber XAU/USD serta BTC/USDT. [Prosedur RC10](../MISSION_14_NATIVE_EVIDENCE_PROCEDURE.md) · [Prasyarat data](../MISSION_26_OPERATOR_DECISION_PACKET.md)
4. **Forward simulasi dan validasi ekonomi.** Lifecycle sintetis diuji melalui replay dan recovery. Sesi forward pada feed aktual, metrik risiko pada sampel pasar, dan evaluasi OOS ekonomi belum tervalidasi.

## Integrasi upstream lanjutan

### Model forecast pada origin yang sama

`tools.run_mission28_forecast` memakai source checkout bersih, checkpoint Safetensors terpin dan inferensi CPU offline. Kandidat memakai kontrak `Candidate` dan jurnal benchmark AzworxQuant. Masing-masing horizon 1, 2 dan 4 menit memiliki **30 origin yang sama** untuk keempat model pada lima skenario development sintetis. Tidak ada kegagalan inference. Kronos memakai OHLC proxy dari dua endpoint close yang tersedia dan fallback volume nol dari upstream. Hasil proxy tidak mewakili evaluasi OHLCV asli.

| Model | MAE 1m | MAE 2m | MAE 4m | Latensi warm rata-rata lintas horizon |
| --- | ---: | ---: | ---: | ---: |
| Last close | 0.51367 | 0.37767 | 0.59233 | 0.03–0.04 ms |
| Moving average | 0.61411 | 0.62256 | 0.70833 | 0.04–0.05 ms |
| Kronos Mini, proxy close | 0.59601 | 0.61308 | 0.65227 | 26.68–57.39 ms |
| TimesFM 2.5 200M | 0.43624 | 0.36495 | 0.48185 | 213.26–252.62 ms |

TimesFM memperbaiki MAE dibanding last close pada ketiga horizon fixture. Biaya komputasi lebih tinggi, dan hasil masih sintetis. Kronos dipertahankan sebagai pembanding penelitian. CPU Torch `2.15.0+cpu`, pandas `3.1.2`, NumPy `2.5.5`, einops `0.8.2`, Hub `2.6.0`, Safetensors `0.8.0` di venv Chronos WSL. SHA-256 ringkasan `fc3bf84ed20fd59bc80f8c0e39472ab2f65aca53ab88946fe4997b0da59c4a96`. Checkpoint disimpan di luar repositori.

| Artefak | Revisi | SHA-256 bobot |
| --- | --- | --- |
| Kronos Mini | `f4e68697d9d5aed55cef5c96aabc3376bcad9f81` | `a7d5f37e2e9fbd9891f7d7d4f72574512dd1f704fee14223e0a8cd0fbf54197c` |
| Kronos Tokenizer Base | `0e0117387f39004a9016484a186a908917e22426` | `59d85f6af76a2c3b8240ea06cb21db4213b4eeca053f246b23e29cf832fc6bee` |
| TimesFM 2.5 200M | `1d952420fba87f3c6dee4f240de0f1a0fbc790e3` | `2f776efe6245e42b24bc4153ffdf61810140210e4bd3b01fb21f7aa779ab6ce8` |

Source Kronos dipin ke `67b630e67f6a18c9e9be918d9b4337c960db1e9a` (MIT). Source TimesFM ke `918df02c9d366b2145bc5876135fa2131d3ed2a6` (Apache-2.0). Alat memeriksa hash kedua konfigurasi Kronos dan ketiga bobot. Jalankan dengan CUDA disembunyikan dan jaringan dimatikan pada lingkungan model terisolasi. Gunakan direktori hasil sebagai `--evidence-root` Terminal untuk membuka tiga benchmark dan diagnostik rank correlation.

```sh
CUDA_VISIBLE_DEVICES=-1 HF_HUB_OFFLINE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m tools.run_mission28_forecast --workspace /path/to/new-results --kronos-source /path/to/kronos-source --kronos-model /path/to/kronos-mini --kronos-tokenizer /path/to/kronos-tokenizer --timesfm-source /path/to/timesfm-source --timesfm-model /path/to/timesfm-checkpoint
```

### Contoh executable dan integrasi read-only

| Kandidat | Contoh aktual | Hasil di AzworxQuant |
| --- | --- | --- |
| RD-Agent | `RAGEvoAgent._get_overall_feedback` dari source terpin melanjutkan generator pada fixture berhasil dan berhenti pada fixture gagal. | Evaluator siklus berikutnya menerima ringkasan trial development terverifikasi dari sesi berjalan dan memori. |
| TradingAgents | `cacheKeyOf` dijalankan lewat Node 26 dengan tiga asersi pemisahan sesi dan peran. | Sidik konteks Council mengikat sesi, siklus, peran, dan isi konteks. |
| Vibe-Trading | `_reject_mixed_currency` menerima dua simbol USD dan menolak USD/USDT dengan resolver settlement fixture. | Guard berguna bagi portofolio campuran. Batch lokal tetap satu instrumen sehingga tidak memerlukan mesin komposit. |
| Qlib | `calc_ic` upstream menghasilkan rank IC 0.9486832981 pada fixture ties. Prediksi konstan tidak memiliki rank IC. | Forecasting Lab menyajikan korelasi per skenario untuk perubahan prediksi dan outcome pada origin cocok. |
| OpenBB | `SeriesData` dan transform BLS menerima ekspor lokal, memfilter periode, dan mempertahankan metadata vintage. | CLI ekspor read-only dengan cutoff eksplisit. |
| CCXT | Paket 4.5.96 menjalankan `binance.parse_market` offline dengan fixture exchangeInfo dan cache margin kosong. | Tick 0.01, step 0.00001 dan minimum notional 5 cocok dengan upstream. Snapshot lokal tersegel tampil di Market Data. |

Contoh RD-Agent, TradingAgents, Vibe-Trading, Qlib dan OpenBB menjalankan fungsi atau kelas yang dipilih dari source terpin dengan fixture pengganti dependensi layanan. Tidak ada startup proses agen upstream atau penggunaan tool finansial. Source dan notice tetap di direktori operator `AzworxQuant/m28-upstream`. Source Binance dari wheel CCXT memiliki SHA-256 `6e0f9e78e3b9c6cabe44e69b679b3fe032dfe88f393a3ce13dbed2d219652105` dan berbeda dari file inventaris source. Demo memakai wheel tersebut, tanpa request bursa.

```sh
python -m tools.run_mission25_market --workspace /path/to/terminal-workspace --exchange-info /path/to/reviewed-exchangeInfo.json --sha256 <sha256>
python -m tools.run_mission23_macro export-openbb --workspace /path/to/cpi-workspace --as-of 2026-12-09T09:00:00+00:00
```

### Persiapan rilis dan build

Endpoint kalender iCalendar resmi BLS juga mengembalikan HTTP 403 dari mesin lokal. Baseline CPI sebelumnya masih tersedia dan perintah import/poll tetap siap untuk file HTML resmi yang diperoleh secara sah. Pemeriksaan registry RC10 mengembalikan exit 3 karena batas usia masih tertutup. Workflow `v6-native-review.yml` mengizinkan dispatch pada cabang misi setelah waktu kelayakan. Pemeriksaan build belum dijalankan.

```sh
python tools/v6_native_validation.py age
gh workflow run v6-native-review.yml --ref feature/v6-research-mvp-completion
```
