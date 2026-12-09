# Mission 17 — Runbook Data Engine Lab

## Lingkungan dan benchmark

Buat venv lokal. Pilih CPython 3.12 atau 3.13 serta Linux x86-64 atau Windows AMD64.

```sh
python -m venv /tmp/aq17-env
/tmp/aq17-env/bin/python -m pip install --only-binary=:all: --no-deps --require-hashes -r requirements-v6-analytics.txt
/tmp/aq17-env/bin/python -m pip check
/tmp/aq17-env/bin/python -m tools.run_mission17_lab benchmark /tmp/aq17-lab --repeats 3
```

Pada Windows gunakan interpreter `Scripts\python.exe` dari venv setempat dan direktori di luar checkout. Flag `--sizes 10000 100000` membatasi run awal. Default mencakup 10.000, 100.000, 1.000.000 dan 5.142.425 tick. Benchmark memakai fixture yang digenerasikan dengan seed 17017, pemrosesan part yang dibatasi dan subprocess per ukuran/backend. Polars diberi dua thread dan DuckDB satu. Proses ukuran maksimum Cloud menggunakan kurang dari 208 MiB peak RSS pada setiap worker evaluasi yang diukur. Batas ini menggambarkan run Cloud dan konfigurasi tersebut.

Output adalah path `benchmark-HASH.json`. Dataset masing-masing tercatat dengan `manifest_sha256` dan `logical_sha256`. Manifest mengikat jumlah baris, sumber, partisi, rentang waktu, kualitas, dan daftar objek Parquet. `verify` memeriksa objek dan hash logis.

```sh
/tmp/aq17-env/bin/python -m tools.run_mission17_lab verify /tmp/aq17-lab MANIFEST_SHA256
/tmp/aq17-env/bin/python -m tools.run_mission17_lab query /tmp/aq17-lab MANIFEST_SHA256 --backend duckdb --partition development
/tmp/aq17-env/bin/python -m tools.run_mission17_lab query /tmp/aq17-lab MANIFEST_SHA256 --backend polars --partition holdout --counts-only
```

Query mengembalikan count, rentang UTC dalam microseconds, spread dalam µ-unit, histogram spread per 1.000 µ-unit, dan ringkasan candle 1/5/15 menit. Candle menggunakan bid. Event pertama di bucket berikutnya dalam partisi memberi waktu ketersediaan. Bucket terakhir, gap, dan permulaan holdout tidak menciptakan close semu pada partisi sebelumnya. Pada fixture simulasi yang sudah diverifikasi, runtime mempertahankan kebijakan slice dan struktur yang sudah ada.

## Dashboard dan integrasi riset

```sh
/tmp/aq17-env/bin/python -m tools.run_mission17_lab dashboard /tmp/aq17-lab/benchmark-HASH.json /tmp/aq17-data.html \
  --bundle /path/to/lightweight-charts.standalone.production.js --license /path/to/LICENSE
/tmp/aq17-env/bin/python -m azworxquant.v6.runtime --demo --engine stdlib-reference --analytical-backend polars
/tmp/aq17-env/bin/python -m tools.run_mission17_lab forecast-baseline /tmp/aq17-lab MANIFEST_SHA256 /tmp/aq17-predictions.sqlite --backend duckdb
/tmp/aq17-env/bin/python -m tools.run_mission17_lab evidence /tmp/fixture-ledger.sqlite DEVELOPMENT_RUN_ID
```

Pilihan runtime adalah `reference`, `polars` dan `duckdb`. Pilihan referensi tetap default dan tidak memerlukan instalasi ini. Backend opsional hanya menerima fixture sintetis yang disetujui dan diverifikasi ulang terhadap candle referensi sebelum memengaruhi input riset. Perintah baseline menyalurkan candle M1 development ke jurnal prediksi offline. Perintah evidence membaca hanya artefak SQLite development sintetis yang tersegel. Tambahkan `--forecast-journal` dan `--forecast-id` jika ingin indikator numerik Forecasting Lab dari run development yang sudah diverifikasi.

Histori, broker, data privat, dan inference eksternal tetap di luar jalur ini. Data Engine Lab berdiri di atas artefak sintetis dan menampilkan ketiga status gate historis secara terpisah. Tenggat publikasi RC10 tetap 10 Desember 2026 pukul 10:08:15.108030 WIB.
