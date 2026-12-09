# Reproduksi Mission 04

Gunakan lingkungan RC10 CPython 3.13 Linux dari [Mission 03](MISSION_03_RUNBOOK.md). Pemilik data meninjau izin pemrosesan lokal dan retensi, lalu menyediakan satu file XAU/USD, manifest hak, checksum, batas sesi UTC, dan spesifikasi instrumen. Simpan file di luar repo. Set `data_kind` ke `synthetic-vendor` untuk uji format sintetis atau `authorized-historical` untuk sesi nyata yang izinnya telah ditinjau.

```bash
dataset=$(python -m azworxquant.v6.tick_import session.csv reviewed-manifest.json /private/data)
AQ_MODE=paper /path/to/rc10/bin/python -m azworxquant.v6.historical "$dataset" /private/runs.db --split UTC_SPLIT
AQ_MODE=paper /path/to/rc10/bin/python -m azworxquant.v6.historical "$dataset" /private/runs.db --split UTC_SPLIT --holdout
```

`UTC_SPLIT` adalah timestamp ISO UTC berakhiran Z yang sejajar menit dan berada di dalam sesi. Split dan konfigurasi disegel pada run development. Holdout menjalankan baseline dengan state kosong pada sisi waktu berikutnya. Hasil dari perubahan kode atau konfigurasi memerlukan jurnal eksperimen baru, tetapi holdout yang telah dibuka harus diperlakukan sebagai data yang sudah terlihat. Harga mengikuti presisi dataset. Kuantitas, step, fee, latensi, slippage dan ambang risiko dapat disetel lewat JSON `--config`; gunakan string untuk Decimal. Kombinasi tick harga serta kuantitas harus dapat diselesaikan tepat dalam sen USD. Gap di atas `--max-gap-seconds` menggagalkan penelitian, dengan maksimum 60 detik. Bar awal yang parsial dan bar terakhir yang belum dikonfirmasi diabaikan.

## Prediksi opsional

Baseline last-close dapat langsung berjalan memakai Python standar. Untuk Chronos, gunakan venv CPU terpisah. Ambil kode resmi Chronos pada commit `e92ce1f306e69c4a2f734057178dc33b7d11e218`. Daftar versi dependensi yang dipakai ada pada `MISSION_04_PREDICTION_DEPENDENCIES.json`. Gunakan wheel Torch CPU `2.15.0+cpu` dari indeks resmi PyTorch. Ambil hanya `config.json` dan `model.safetensors` dari [revisi resmi Chronos-Bolt Tiny](https://huggingface.co/amazon/chronos-bolt-tiny/tree/a0e552de83495b5c28c14c71c374f3e33280b340). Eksportir prediksi memverifikasi hash keduanya sebelum memuat model.

```bash
PYTHONPATH=/path/to/chronos-forecasting/src /path/to/ai/bin/python -m azworxquant.v6.prediction \
  /private/runs.db RUN_ID /private/predictions.db --model /private/chronos-bolt-tiny
```

Prediksi memakai close bid M1 yang sudah tersedia. Forecast disimpan sebelum outcome diselesaikan. Jurnal model bersifat terpisah dari ledger simulasi dan tidak dibaca oleh strategi maupun kebijakan risiko.

Gunakan perintah ekspor dashboard Mission 03 dengan opsi `--compare RUN_ID` yang dapat diulang dan `--predictions /private/predictions.db`. Simpan HTML data historis di luar repo dan perlakukan sesuai batas izin dataset.
