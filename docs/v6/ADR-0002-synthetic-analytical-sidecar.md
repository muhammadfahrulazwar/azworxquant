# ADR V6-0002 — Sidecar analitik sintetis

## Status

Diterima untuk evaluasi sintetis lokal dan opsional dalam Mission 17. Scope ini tidak memberikan persetujuan produksi atau admisi data historis.

## Keputusan

- Polars 2.2.0 dan `polars-runtime-32` 2.2.0 dipakai untuk Parquet dan agregasi vektor atas kolom integer. Validation referensi tetap default karena biaya konversi Python ke frame membuat validator Polars lebih lambat pada pengukuran Cloud.
- DuckDB 1.4.4 dipakai dalam koneksi in-memory tersendiri, dengan auto-install, auto-load dan unsigned extensions dimatikan. Sidecar mengizinkan hanya salinan lokal dari objek Parquet hash-verified, lalu mengunci konfigurasi dan menonaktifkan akses eksternal lain. Memori engine dibatasi 512 MB tanpa spill. Antarmuka publik menggunakan operasi allowlisted dan parameter partisi.
- SQLite tetap menyimpan simulasi, riset dan prediksi resmi. Parser tick historis dan tiga gate admisi tidak berubah. Integrasi pipeline memproyeksikan tick fixture yang telah diverifikasi dan menolak candle alternatif jika hasil berbeda dari referensi.
- Parquet memakai empat kolom signed int64 untuk UTC microseconds, ordinal sumber, bid µ-unit, dan ask µ-unit. Metadata dataset mengikat referensi instrumen, generator dan seed, hash source order, checksum logis, hash fisik tiap objek dan batas partisi. Publikasi memakai helper immutable yang sudah ada, satu part berbatas memori setiap kali, dan manifest ditulis terakhir.

## Review dependency

| Paket | Versi | Lisensi | Bukti provenance |
| --- | --- | --- | --- |
| Polars | 2.2.0 | MIT | Wheel Python universal dan wheel runtime Linux/Windows cocok dengan digest PyPI dan attestation publisher resmi. |
| polars-runtime-32 | 2.2.0 | MIT | Wheel Linux x86-64 dan Windows AMD64 `cp311-abi3` diverifikasi. |
| DuckDB | 1.4.4 | MIT | Empat wheel CPython 3.12/3.13 Linux dan Windows memakai hash yang sama dengan review sebelumnya. Bukti attestation distributor tercatat pada audit lokal Mission 16. |

Tiga query OSV pada versi di atas memberi respons kosong. Temuan ini mencerminkan hasil query saat audit. Ketiga wheel Polars menyimpan file LICENSE paket. Lockfile `requirements-v6-analytics.txt` mengikat distribusi wheels. Python 3.12 dan 3.13 Linux dipakai dalam verifikasi Cloud. Wheel Windows diverifikasi asal dan hash-nya. Eksekusi Windows memerlukan runner yang tersedia.

Versi Polars ditetapkan dari tag resmi `py-2.2.0` pada `08b2814ce6386c0efe0fea512912353f42a8b7b6`. Artefak vendor dan notice lisensi tetap di distribusi wheel. Repo hanya menyimpan lockfile dan metadata review. Scope adopsi V5 DuckDB tetap terpisah. [Polars release](https://github.com/pola-rs/polars/releases/tag/py-2.2.0) · [Polars MIT](https://github.com/pola-rs/polars/blob/py-2.2.0/LICENSE) · [DuckDB 1.4.4](https://github.com/duckdb/duckdb/releases/tag/v1.4.4) · [ADR adopsi V5](../adr/0006-limited-dependency-adoption.md)

## Konsekuensi

Offline core tetap berjalan tanpa Polars dan DuckDB. Penggunaan Parquet di lab memerlukan wheel opsional. Byte fisik antar writer atau versi boleh berubah dan mendapat hash fisik baru. Perbandingan antar layout menggunakan hash logis dan hasil agregasi. Rekam ulang benchmark jika schema, generator, backend, atau perangkat berubah.
