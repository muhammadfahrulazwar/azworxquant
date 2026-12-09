# Mission 16 — Runbook Forecasting Lab

## Benchmark offline

Dari root checkout, simpan jurnal di luar repositori. Pilih statistik dan mock untuk memeriksa instalasi tanpa key, bobot, atau layanan eksternal.

```sh
python -m tools.run_mission16_forecast run /tmp/aq16-lab.sqlite --models mock-linear
python -m tools.run_mission16_forecast read /tmp/aq16-lab.sqlite RUN_ID
python -m tools.run_mission16_forecast dashboard /tmp/aq16-lab.sqlite RUN_ID /tmp/aq16-lab.html \
  --bundle /path/to/lightweight-charts.standalone.production.js --license /path/to/LICENSE
```

Gunakan `id` dari keluaran benchmark sebagai RUN_ID. Dashboard memverifikasi hash aset Lightweight Charts 5.3.0 yang juga diperiksa Foundation CI. Tabel menampilkan model terblokir tanpa skor. Pemilih grafik menampilkan target pada satu skenario dan satu model. Flag `--scenario`, `--window`, dan `--horizon` mengatur perbandingan. Tanpa `--models`, jalankan last-close dan moving average saja.

Generator mencakup tren, sideways, perubahan volatilitas, pergantian rezim, dan gap. Mode default `development` menggunakan manifest persetujuan `fixtures/forecast_lab_v1.json`. Partisi `holdout` memakai tanggal terpisah dan tersedia untuk baseline atau model lokal saja. Konteks harus berurutan dan tersedia pada origin. Target adalah close bar pada langkah terakhir horizon. Jalur yang melewati gap tetap belum terselesaikan. Forecast yang tiba pada atau setelah deadline close target dihitung sebagai terlambat.

Perbandingan MAE, RMSE, dan arah dihitung pada pemeriksaan yang semuanya punya outcome sah. Model yang tidak tersedia terlihat terpisah. Jika kandidat berjalan tetapi gagal menyelesaikan seluruh origin, ukuran populasi bersama menyusut. Perbandingan tanpa origin bersama tidak menghasilkan skor. Arah memakai tanda prediksi dikurangi last close. Interval memakai kuantil terendah dan tertinggi, dan quantile loss memakai pinball loss target horizon akhir. Metrik sintetis hanya menunjukkan perilaku engineering.

## Chronos-Bolt Tiny di Linux atau WSL

Pakai venv CPU Mission 14 dan artefak hash-pinned di `prediction.py`. Kode Chronos berada pada commit `e92ce1f306e69c4a2f734057178dc33b7d11e218`. Forecast Chronos memakai median p50 dengan interval p10–p90. Perbandingan yang memilih Chronos menampilkan statistik titik median, sementara baseline tetap memakai aturan deterministik last-close dan rata-rata historis.

```sh
PYTHONPATH=/path/to/chronos-forecasting/src ~/aq/venv-chronos/bin/python \
  -m tools.run_mission16_forecast run /tmp/aq16-local.sqlite \
  --models chronos-bolt-tiny --chronos-dir /path/to/chronos-bolt-tiny \
  --memory-mib 4096 --cpu-seconds 120
```

Batas memori adalah ruangan alamat proses Linux, sedangkan dashboard melaporkan peak RSS. Sesi menjalankan model lokal satu per satu dan membebaskan model saat proses keluar. Jika venv atau bobot tidak tersedia, baca status di laporan. Rincian lingkungan dan digest asli tersedia di prosedur Mission 14. [Prosedur Mission 14](MISSION_14_NATIVE_EVIDENCE_PROCEDURE.md)

Untuk PredictionAnalyst offline, gunakan `python -m azworxquant.v6.runtime --demo --engine stdlib-reference --forecast-lab /tmp/aq16-lab.sqlite --forecast-lab-run RUN_ID`. Runtime membaca ringkasan development tersegel dan meneruskan indikator numerik terpilih. Jurnal holdout ditolak.

## Deployment numerik HTTPS milik operator

Adapter `numerical-forecast-v1` diimplementasikan terhadap kontrak berikut. Isi profil berdasarkan deployment yang telah ditinjau, dengan model dan versi yang memang dilayani. Gateway tidak menyimpulkan arsitektur model dari nama yang dikembalikan. Contoh konfigurasi memakai domain dummy, mode offline, profil nonaktif dan tarif unknown.

```sh
python -m tools.run_mission16_forecast validate configs/forecast_gateway.example.json
```

Kontrak mengirim POST ke `api_base_url` ditambah `forecast_path` dengan JSON dan bearer token dari `api_key_env_var`. Request berisi `model`, `start_utc`, `origin_utc`, `frequency_seconds` (60), array `close` berurutan, `horizon`, array `quantiles`, dan `point_statistic` (`mean` atau `median`). Gateway menghitung kembali hash dataset dan membandingkan setiap observasi dengan irisan generator yang disetujui sebelum mengirim data.

Respons mengembalikan `model`, echo `origin_utc`, `point_statistic` dan array `points` sebanyak horizon. Respons opsional mengandung `revision`, array `quantiles` berisi objek `{"level":0.1,"values":[...]}`, `usage.total_tokens`, dan `reported_cost_nano_usd` integer. Jika request meminta kuantil, respons perlu mengembalikan level yang sama, berurutan, tanpa crossing. Jika `forecast_revision` dipasang, respons perlu cocok dengan revisi itu. `model_aliases` memakai aturan Mission 15B. Gateway mengukur latency dan membentuk waktu ketersediaan sendiri. Biaya laporan yang melebihi estimasi menghentikan percobaan berikutnya, dan angka provider tetap terpisah dari estimasi.

Untuk verifikasi lokal setelah persetujuan biaya dan endpoint, isi profil, enable, pilih tier yang sudah diverifikasi, dan tetapkan plafon request dan biaya. Jika struktur biaya deployment berbasis per-request, isi harga tetap yang disepakati. Tanpa tarif yang diverifikasi, biarkan unknown. Jalankan satu permintaan sintetis:

```sh
python -m tools.run_mission16_remote_smoke --config /path/to/gateway.json \
  --provider dedicated_forecast --model owner/model-v1 --prompt-key \
  --authorize-endpoint --authorize-cost
```

Hilangkan `--prompt-key` jika variabel environment telah diisi. Perintah ini membuat maksimal satu request inference. Discovery opsional dapat melakukan satu GET metadata terlebih dahulu. Kode keluar 0 berarti respons lolos kontrak, 1 berarti diblokir atau gagal, dan 2 berarti argumen atau konfigurasi awal invalid. Output menunjukkan identitas, revisi, origin, ketersediaan, token dan biaya jika ada. Sesi Cloud memverifikasi jalur ini lewat mock. Tidak ada endpoint live yang dibuat atau digunakan.
