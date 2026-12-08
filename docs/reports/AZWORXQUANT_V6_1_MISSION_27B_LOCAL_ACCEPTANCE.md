# AZWORXQUANT V6.1 — Penerimaan Windows dan 9Router Mission 27B

**Status akhir** — Regresi Windows dan Edge lulus. Penerimaan ulang 9Router dari `1ca017b` gagal pada validasi respons MacroAnalyst. Bukti percobaan awal dan perbaikan dipertahankan.

Pengujian lanjutan pada `e22139c` dicatat dalam [laporan perbaikan Gateway](AZWORXQUANT_V6_1_MISSION_27B_GATEWAY_REPAIR.md). Empat peran selesai sebelum ChallengerProposer berhenti pada `response_invalid_schema`.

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

## Perbaikan setelah pengujian awal

Batas transport dapat disimpan di **AI Gateway → Advanced Settings** pada rentang 1–60 detik. Profil lokal baru memakai 60 detik. Profil tersimpan mempertahankan nilai sebelumnya sampai operator memperbaruinya. Broker mengambil batas paling awal antara timeout profil dan deadline sesi monotonic. Worker IPC memakai deadline sesi yang sama, termasuk sisa waktu setelah pemulihan. Supervisor tetap memantau deadline dan pembatalan ketika transport aktif.

Ledger SQLite tetap menahan token dan biaya sebelum permintaan dikirim. Penggunaan valid yang diterima broker setelah pembatalan atau deadline tetap dibukukan, sementara hasilnya dibuang untuk Council. Timeout jaringan tanpa respons lengkap mempertahankan reservasi. Duplikat atas permintaan yang sudah tercatat tetap diblokir setelah broker dimulai ulang. Combo, fallback internal router, izin, dan batas permintaan yang telah ada tetap digunakan.

### Temuan dari sepuluh tes Windows

- Enam tes terkait kalender atau capture BLS di Mission 23, 25, dan 26 dipengaruhi oleh `ZoneInfo("America/New_York")` yang gagal pada interpreter Windows awal. Wheel `tzdata==2026.6` berlisensi Apache-2.0, dipin untuk Windows, dan diinstal dengan verifikasi SHA-256. Pemeriksaan versi ini di OSV mengembalikan nol advisory. Probe menunjukkan UTC−05:00 pada Desember dan UTC−04:00 pada Juni. [Rilis dan hash wheel](https://pypi.org/project/tzdata/2026.6/#files)
- Dua tes Terminal BLS menggunakan capture Juni 2025 untuk observasi September dan Oktober 2025. Fixture sekarang memakai 12 November 2025. Validator produksi tetap menolak observasi masa depan.
- Dua tes workflow Mission 22 dan 22B lulus saat direproduksi secara terfokus. Penyebab persis kegagalan awal belum tercatat pada log worker. Probe terpisah mereproduksi `WinError 5` saat `os.replace` mengganti file tahap yang sedang dibaca Windows. Worker kini mencoba kembali publikasi status tahap secara terbatas bila Windows menolak penggantian file sementara. Percobaan ini berlaku pada file status lokal.

### Verifikasi mock

- HTTP loopback menyelesaikan respons setelah 26 detik dan merekonsiliasi 1.480 token. Panggilan terpisah dengan 0,7 detik tersisa berhenti pada deadline sesi. Broker mempertahankan 2.156 token karena usage tidak diterima sebelum koneksi ditutup.
- Deadline dan pembatalan menutup masing-masing job ketika provider fixture masih tertahan. Kedua respons valid yang datang belakangan dicatat sebesar 1.480 token tanpa memulai tahap berikutnya. Tes pemulihan menjaga reservasi dan memblokir pemanggilan duplikat.
- IPC mock menerima respons pada detik ke-31. UI Edge menyimpan timeout eksplisit 45 detik dan membersihkan kolom kunci setelah koneksi mock.
- Suite pertama setelah perbaikan menghasilkan 328 lulus, 14 skip, dan satu kegagalan. Tes lama masih mengharapkan default 25 detik. Assertion diperbarui untuk default baru 60 detik.
- Suite final pada Windows dengan Microsoft Edge wajib selesai dalam 345,827 detik. Dari 343 tes, 329 lulus, 14 dilewati, dan nol gagal atau error. Kesepuluh tes yang sebelumnya bermasalah dan seluruh 11 tes Mission 27 lulus. Rincian tes dan alasan skip tercatat dalam bukti mesin.

### Penerimaan ulang 9Router pada Windows — FAIL

Pada 9 Desember 2026 WIB, Terminal di Edge menjalankan satu sesi terotorisasi dari `1ca017bcdcd6754ec5a46bfe7702aefed79a78bd`. Discovery terautentikasi mengonfirmasi combo `azworxquant` pada 9Router 0.5.128. Katalog lokal mencatat tarif nol untuk 11 anggota pool. Harga OpenCode mengonfirmasi seluruh anggota dan model pemilih `oc/jev-1.13-free` gratis. 9Router tetap memilih model dan mengelola fallback internal. [Harga OpenCode](https://opencode.ai/docs/console/models/#pricing)

Terminal memakai timeout Gateway 60 detik, deadline sesi 120 detik, maksimum tujuh permintaan, 16.384 token, headroom 1.024 per permintaan, USD 0, satu siklus, dan satu eksperimen. Sesi `7e9f22bda2a94d3a91d27efa7f352cd6` berhenti setelah 13,528 detik pada permintaan pertama. Broker menerima model `subq-savant-1.4-free` dalam 11.980,676 ms dan membukukan 1.606 token dari reservasi 2.156, termasuk 468 token reasoning dalam total. Ledger 9Router cocok dengan 1.094 token prompt dan 512 token completion, dengan biaya tercatat USD 0. Respons chat tidak mencantumkan biaya.

Setelah rekonsiliasi, validator Council menolak respons MacroAnalyst dengan `invalid_response`. Completion mencapai batas output 512 token. Alasan selesai upstream dan konten mentah respons tidak tersedia pada bukti yang tersimpan, sehingga persyaratan spesifik yang gagal belum teridentifikasi. AzworxQuant tidak mengulang permintaan. Initialization, provenance, observations, features, macro, dan forecast selesai. Nol dari tujuh peran Council selesai. Proposal, validasi, eksperimen, evaluasi, kritik, dan refleksi belum tercapai.

Terminal menyimpan job dengan status administratif `completed`, alasan berhenti `invalid_response`, dan nol siklus selesai. Histori menampilkan satu sesi setelah reload di Edge, dan baris yang sama diverifikasi dari SQLite read-only.

## Bukti

[Bukti mesin](../v6/MISSION_27B_EVIDENCE.json) · [Runbook](../v6/MISSION_27_RUNBOOK.md) · [Kontrak akuntansi](../v6/PROVIDER_COMPATIBILITY_AND_ACCOUNTING.md)

## Tindak lanjut kompatibilitas Gateway

Perbaikan berikutnya diuji dengan provider sintetis. Hasil penerimaan 9Router historis di atas tetap berlaku untuk commit yang diuji saat itu. [Laporan implementasi perbaikan](AZWORXQUANT_V6_1_MISSION_27B_GATEWAY_REPAIR.md) · [Prosedur penerimaan ulang](../v6/MISSION_27_RUNBOOK.md)
