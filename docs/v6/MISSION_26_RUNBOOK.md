# Mission 26 — Runbook benchmark kuantitatif

## Reproduksi benchmark

Gunakan checkout yang bersih dan workspace baru di luar repo. Opsi Chronos menerima artefak CPU dari alat Mission 22. Tanpa opsi itu, kedua baseline tetap dapat diuji dan Chronos diberi status unavailable.

```sh
python -m tools.run_mission22_chronos --source /path/to/pinned-chronos-source --model /path/to/pinned-model --output /tmp/aq26-chronos.json
python -m tools.run_mission26_benchmarks --workspace /tmp/aq26-benchmark --chronos /tmp/aq26-chronos.json
```

Gunakan environment CPU Chronos yang sudah diverifikasi untuk perintah pertama. Jalankan Terminal dengan `--research-chronos /tmp/aq26-chronos.json`. Buka **Strategy Research Lab**, jalankan batch sintetis, buka hasil, dan pilih metrik ranking. Ranking memakai base scenario. Equity, drawdown dan stress tetap dipisahkan per fold. Penyesuaian slippage fixed-fill menambah biaya $0,05 per sisi pada fill dan mark likuidasi akhir. Itu sensitivity accounting dengan jalur yang tetap, tanpa replay ulang perubahan keputusan.

**Forecasting Lab** menampilkan perbandingan pada 57 origin yang sama dan target satu menit. Forecast coverage adalah bagian origin pembanding yang memiliki prediksi. Interval coverage adalah bagian nilai aktual dalam p10–p90. Tidak ada metode uncertainty tambahan yang dipaksakan ke baseline.

## Pemindahan baseline CPI ke Windows

Hentikan koleksi selama transfer workspace. Dari Linux, buat direktori tujuan kosong dan salin database melalui SQLite backup:

```sh
python -m tools.run_mission26_cpi_backup --source /tmp/aq25-cpi/macro-bls.sqlite --output /tmp/aq26-transfer/macro-bls.sqlite
```

Pindahkan file `macro-bls.sqlite` ke direktori privat Windows. Cocokkan SHA-256 dengan keluaran backup:

```powershell
Get-FileHash "$env:LOCALAPPDATA\AzworxQuant\aq25-cpi\macro-bls.sqlite" -Algorithm SHA256
py -3.13 -m tools.run_mission25_cpi --workspace "$env:LOCALAPPDATA\AzworxQuant\aq25-cpi" --period 2026-11-01
```

Gunakan file backup tunggal dan hindari polling paralel dari dua salinan workspace. SQLite backup menjaga baseline, raw capture dan ledger reservasi. Command mempertahankan jadwal 10 Desember 2026 pukul 20.30 WIB dari capture yang diverifikasi. Jika rilis sudah terlewat, command tidak merekonstruksi timestamp observasi pertama. Implementasi transfer diverifikasi pada Linux; eksekusi Windows masih perlu diverifikasi lokal. [Runbook capture](MISSION_25_RUNBOOK.md)

## Verifikasi dan kontrol akses

Jalankan suite wajib dengan aset browser dan env dari [Runbook Mission 24](MISSION_24_RUNBOOK.md). Tambahkan `AQ_M26_CHRONOS` untuk pemeriksaan artefak CPU dan `AQ_M26_SCREENSHOTS` untuk menangkap kedua halaman. Lanjutkan riset sintetis selama [keputusan akses data](MISSION_26_OPERATOR_DECISION_PACKET.md) masih terbuka.
