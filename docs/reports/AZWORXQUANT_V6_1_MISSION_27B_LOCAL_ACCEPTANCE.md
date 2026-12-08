# AZWORXQUANT V6.1 — Penerimaan Windows dan 9Router Mission 27B

Pengujian 9 Desember 2026 WIB memakai commit `00bde1de98fad7125d3805b93fd3d30c73cc6335` pada Windows 11 x64, Python 3.13.17, dan Microsoft Edge 158.0.4370.61. Checkout di-fast-forward ke commit tersebut. File lokal `uv.lock` dipertahankan. Launcher PowerShell berhasil membuka Terminal. Pengujian memakai workspace sintetis baru di luar repo untuk menjaga workspace operator.

## Regresi Mission 27

Enam tes lulus dalam 15,249 detik, termasuk siklus mock terautentikasi di Edge. Percobaan awal melaporkan satu kegagalan setup karena variabel path aset chart belum disetel. Tes dijalankan kembali dengan bundle dan lisensi lokal yang diverifikasi Terminal.

## Penerimaan provider nyata — FAIL

Terminal mengonfirmasi discovery untuk combo `azworxquant` pada 9Router 0.5.128. Katalog harga lokal 9Router mencatat tarif nol untuk 11 anggota pool OpenCode. Tabel penyedia juga mencantumkan tarif gratis untuk anggota pool dan model pemilih Smart Router `oc/jev-1.13-free`, yang diidentifikasi dari implementasi 9Router terpasang. Satu entri lama untuk DeepSeek Free tercatat USD 0,00014168 pada 16 November. Entri Desember terakhir yang diperiksa untuk model itu mencatat USD 0. Konfigurasi combo dan pemilihan model otomatis dipertahankan. [Harga OpenCode](https://opencode.ai/docs/console/models/#pricing)

Terminal mengirim satu sesi dengan batas tujuh permintaan, 16.384 token, headroom 1.024 per permintaan, USD 0, satu eksperimen, satu siklus, dan 120 detik. Empat peran Council selesai menggunakan model `subq-savant-1.4-free`. Permintaan kelima mencapai timeout transport broker 25 detik pada ChallengerProposer. AzworxQuant berhenti tanpa retry. Sesi tercatat dalam histori dengan status job `completed`, alasan berhenti `timeout`, durasi 47,796 detik, dan nol siklus selesai.

| Peran | Estimasi | Reservasi | Token respons | Dibebankan | Latensi broker (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| MacroAnalyst | 1.132 | 2.156 | 1.496 | 1.496 | 9.281,341 |
| StructureAnalyst | 1.056 | 2.080 | 1.235 | 1.235 | 4.612,260 |
| PredictionAnalyst | 994 | 2.018 | 1.185 | 1.185 | 2.621,608 |
| RiskReviewer | 950 | 1.974 | 1.232 | 1.232 | 4.312,120 |
| ChallengerProposer | 1.400 | 2.424 | — | 2.424 | 25.036,925 |

Keempat respons yang diterima cocok satu per satu dengan jumlah token prompt dan completion pada ledger 9Router. Broker menerima 5.148 token dan membebankan 7.572 token, termasuk reservasi yang dipertahankan saat timeout. Catatan terlambat 9Router menunjukkan respons dari model yang sama dengan 1.702 token. Total ledger router untuk lima panggilan adalah 6.850 token dan USD 0. Respons chat yang diterima Terminal tidak memuat nilai biaya. Ledger 9Router mencatat USD 0 pada kelima baris. Log yang tersedia tidak mengukur seluruh aktivitas internal pemilih atau fallback.

Initialization, provenance, observations, features, macro, dan forecast selesai. Council gagal setelah empat peran. Evaluator dan ReflectionArchivist tidak dipanggil. Proposal, validasi, eksperimen, evaluasi, kritik, dan refleksi belum tercapai. Satu sesi tersimpan dan diverifikasi dari SQLite yang dibuka kembali secara read-only. Bukti ini mencakup rekonsiliasi respons yang diterima dan perilaku fail-closed saat timeout.

## Regresi penuh Windows — FAIL

Satu eksekusi `python -m unittest discover -s tests -v` memeriksa 338 tes dalam 318,919 detik. Sebanyak 314 lulus, 14 dilewati, 7 gagal pada assertion, dan 3 mengalami error. Tes Mission 27 dan pengujian khusus UI Provider Settings di Edge lulus dalam suite ini.

- Kalender BLS memerlukan `America/New_York`. Probe `ZoneInfo` pada interpreter yang sama menghasilkan `ZoneInfoNotFoundError` dan mengonfirmasi bahwa `tzdata` tidak tersedia. Kalender yang kosong atau `official_schedule_unavailable` muncul pada tes Mission 23, 25, dan 26.
- Dua tes Terminal BLS menghasilkan `duplicate_or_future_period`. Tes revisi Mission 23 menyimpan satu capture dari dua yang diharapkan.
- Tes browser Mission 22 tidak menemukan heading `Verified strategy comparisons` dalam 5 detik. Tes endpoint secret Mission 22B menerima `worker_failed`.
- Skip mencakup kandidat NautilusTrader dan RC10 terisolasi, engine opsional, pembuatan symlink, artefak Chronos lokal, dan workbook revisi resmi.

Simpan diagnostik Windows ini bersama bukti timeout. Pengujian ulang provider memerlukan otorisasi siklus baru. Rekonsiliasi sesi ini sudah mencakup baris terlambat dari 9Router.

## Bukti

[Bukti mesin](../v6/MISSION_27B_EVIDENCE.json) · [Runbook](../v6/MISSION_27_RUNBOOK.md) · [Kontrak akuntansi](../v6/PROVIDER_COMPATIBILITY_AND_ACCOUNTING.md)
