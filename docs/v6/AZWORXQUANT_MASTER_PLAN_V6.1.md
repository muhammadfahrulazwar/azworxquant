# AzworxQuant Master Plan V6.1

## Batch Mission 02

1. Akuisisi checkout referensi di luar worktree dan catat revisi.
2. Pertahankan reproduksibilitas fixture V6.0 dan regresi V5.
3. Hubungkan observasi struktur kausal ke bar tutup dari replay yang sama.
4. Simpan bukti hasil simulasi melalui transaksi SQLite lokal.
5. Uji RC10 dalam venv tersendiri dan catat perbedaan API serta status dependensi.
6. Jalankan workflow V6 dan Foundation pada draft PR #2.

## Batch berikutnya

| Urutan | Paket kerja | Bukti penerimaan |
| --- | --- | --- |
| 1 | Adapter sandbox RC10 | XAU/USD quote parity, ketepatan fee, slippage dan waktu fill, kas/posisi serta penghentian risiko, OSV dan audit native. |
| 2 | Pilot tick XAU/USD berizin | Identitas feed dan spesifikasi instrumen, izin, coverage dan timezone, manifest serta hasil validasi data. |
| 3 | Riset struktur dan rekonsiliasi | Holdout kronologis, cost stress, definisi order block yang dapat diuji, posisi terbuka dan recovery yang direkonsiliasi. |
| 4 | Operator dan AI terisolasi | CLI inspeksi lalu UI sesuai kebutuhan, evaluasi model oleh evaluator tetap, otorisasi alat yang terpisah dari engine. |

Status dan batas penilaian adopsi tercantum pada [matriks integrasi](INTEGRATION_MATRIX.md).
