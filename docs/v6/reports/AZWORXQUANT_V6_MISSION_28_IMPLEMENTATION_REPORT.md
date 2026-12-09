# AZWORXQUANT V6.1 — Laporan implementasi Mission 28

## Status dan pengiriman

Baseline `main` cocok dengan `0bad8a06adbe778baf18414a26ae1d4b34b97ad8`. Implementasi berakhir pada `39478e6` di cabang `feature/v6-research-mvp-completion`. Satu [draft PR #4](https://github.com/muhammadfahrulazwar/azworxquant/pull/4) menargetkan `develop`. Cabang lama, PR #1, workspace privat, dan `uv.lock` dipertahankan. Status produk tetap **Research Preview**, dengan alur riset sintetis yang dapat dijalankan dan penerimaan pasar nyata yang masih terbuka.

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
- Matriks membedakan integrasi executable, adaptasi, kandidat terisolasi, referensi, dan komponen tertunda. Tidak ada dependency upstream baru. TradingAgents dan Vibe-Trading tetap referensi. Benchmark Kronos dan TimesFM serta demo executable OpenBB, CCXT dan Qlib belum dijalankan. [Matriks integrasi](../OPEN_SOURCE_COMPONENT_INVENTORY.md)

## Penerimaan tersisa

1. **Provider nyata.** Verifikasi memerlukan otorisasi operator. Batas uji adalah satu siklus, tujuh request, 16.384 token, hanya bukti sintetis dan biaya nol. Efektivitas `reasoning_effort` pada rute 9Router belum terbukti.
2. **CPI November.** Impor HTML resmi yang telah diperiksa ke workspace baseline yang sama dengan `python -m tools.run_mission23_macro import-calendar --workspace <workspace> --calendar-file <html> --calendar-sha256 <sha256>`. Dalam jendela mulai 20.30 WIB selama 30 menit, jalankan `python -m tools.run_mission25_cpi --workspace <workspace> --period 2026-11-01`. Nilai rilis dan waktu pertama teramati belum tersedia pada 9 Desember. [Runbook CPI](../MISSION_25_RUNBOOK.md)
3. **RC10 native dan data pasar.** Batas usia RC10 native terbuka **10 Desember 2026 pukul 10.08.15 WIB**. Jalankan build terisolasi dan tinjau buktinya setelah ambang waktu. Replay historis juga memerlukan keputusan owner dan bukti akses-retensi per sumber XAU/USD serta BTC/USDT. [Prosedur RC10](../MISSION_14_NATIVE_EVIDENCE_PROCEDURE.md) · [Prasyarat data](../MISSION_26_OPERATOR_DECISION_PACKET.md)
4. **Forward simulasi dan validasi ekonomi.** Lifecycle sintetis diuji melalui replay dan recovery. Sesi forward pada feed aktual, metrik risiko pada sampel pasar, dan evaluasi OOS ekonomi belum tervalidasi.
