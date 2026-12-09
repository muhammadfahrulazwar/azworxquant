# Reproduksi Mission 03

Jalankan dari root repositori. RC10 memerlukan Python 3.13 Linux x86-64 untuk wheel yang dipin. Gunakan venv khusus dan simpan artefak di direktori kerja pribadi di luar repo.

```bash
python3.13 -m venv /tmp/aq-rc10
p=/tmp/aq-rc10/bin/python
"$p" -m pip install --only-binary=:all: --require-hashes -r requirements-v6-rc10.txt
"$p" -m pip check
"$p" -m unittest discover -s tests -p 'test_v6_mission03.py' -v
AQ_MODE=paper "$p" -m azworxquant.v6.rc10 --strategy S2 --database /tmp/aq-m3.sqlite
```

Rerun perintah replay pada database yang sama untuk merekonsiliasi checkpoint dan memperoleh ID yang sama. Apabila proses terputus, replay memulai fixture dari awal dan mencocokkan fill yang sudah tersimpan. Sampai selesai, run belum mempunyai snapshot final. Periksa paritas dengan interpreter V1 terpisah sesuai [panduan V6](README.md).

```bash
python -m tools.v6_compare_rc10 --v1-python /path/to/v1/bin/python --rc10-python "$p"
```

## Dashboard replay

Ambil rilis npm yang dipin di direktori luar repo dengan `npm pack lightweight-charts@5.3.0 --ignore-scripts`. Ekstrak `package/dist/lightweight-charts.standalone.production.js` dan `package/LICENSE`. CLI memverifikasi SHA-256 kedua file. Tampilkan HTML di browser lokal sesuai kebijakan perangkat.

```bash
python -m azworxquant.v6.dashboard /tmp/aq-m3.sqlite RUN_ID \
  /path/to/package/dist/lightweight-charts.standalone.production.js \
  /path/to/package/LICENSE /tmp/aq-m3.html
```

## Impor sesi berizin

Owner menyediakan file satu sesi, checksum asli, spesifikasi vendor XAU/USD, batas waktu sesi dalam UTC, dan referensi bukti izin penggunaan riset lokal serta retensi. Isi manifest dengan `provider`, `feed`, `symbol` (`XAU/USD`), `instrument_spec_ref`, `rights_ref`, `approved_by`, `rights_scope` (`local-research-and-retention`), `sha256`, `session_start_utc`, `session_end_utc`, `price_precision` dan `format`. Gunakan `histdata-est` untuk layout tick Generic ASCII tanpa header dengan zona EST tetap dan volume 0. Gunakan `utc-csv` untuk ekspor vendor yang sudah dinormalisasi secara terdokumentasi ke header `event_utc,bid,ask`, dengan timestamp ISO 8601 berakhiran `Z`. Metadata hak adalah rujukan keputusan manusia. Validator memeriksa kelengkapan deklarasi, checksum, skema, waktu sesi, urutan dan harga.

```bash
python -m azworxquant.v6.tick_import /path/to/session.csv /path/to/reviewed-manifest.json /path/to/private-store
```

File mentah dan manifest disimpan sesuai SHA-256 di luar repo. Manifest dipublikasikan setelah file mentah, sebagai indikator sesi impor selesai. CLI engine tetap terbatas pada fixture sintetis.
