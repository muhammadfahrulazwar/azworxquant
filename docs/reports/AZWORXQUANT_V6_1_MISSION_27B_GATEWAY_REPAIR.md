# Mission 27B — Perbaikan kompatibilitas Gateway

Basis implementasi `83d2b51eb99076f093ffd3535e6217cb62ef29a9` pada `feature/v6-integration-mvp`. Penerimaan ulang Windows dan provider nyata masih menunggu verifikasi operator.

## Penyebab yang dapat direproduksi

Pada percobaan sebelumnya, ledger merekonsiliasi 1.094 token prompt dan 512 token completion. Sebanyak 468 token completion adalah reasoning, sehingga maksimum 44 token tersisa untuk konten pada batas 512. Mock mereproduksi completion 512/468 dengan JSON terpotong dan `finish_reason: length`. Catatan historis tidak menyimpan alasan selesai atau isi respons. Truncation cocok dengan pemakaian yang diperoleh, tetapi kategori historis yang tepat belum dapat dipastikan. [Catatan penerimaan awal](AZWORXQUANT_V6_1_MISSION_27B_LOCAL_ACCEPTANCE.md)

## Perubahan

- Profil Terminal baru meminta 1.024 output token untuk enam opini Council dan 2.048 untuk ChallengerProposer. Profil menerima bilangan bulat hingga 16.384 dan pengaturan UI dibatasi lagi oleh budget profil. Broker mengizinkan kapasitas tambahan hanya untuk route dan payload proposal. Profil lama memakai batas tersimpan sampai operator menyimpan pengaturan baru.
- `max_tokens` tetap menjadi default untuk 9Router. Gateway yang mensyaratkan `max_completion_tokens` dapat memilih parameter itu. Permintaan tetap memakai combo atau route yang dipilih melalui discovery dan konfigurasi. 9Router tetap mengelola seleksi model dan fallback internal. Alias respons tetap dicocokkan dengan daftar izin.
- Prompt opini menyebut dua field wajib. Prompt proposal menambahkan bentuk parameter S3, sitasi, hipotesis, hasil yang diharapkan, keterbatasan, dan falsifikasi. Payload bukti per peran dipertahankan. Validator tetap memeriksa field secara ketat, kandidat yang tersedia, sitasi, batas narasi, dan integritas proposal sebelum eksperimen.
- Enam kategori respons membedakan truncation, konten kosong, JSON rusak, schema invalid, identitas model tak terduga, dan alasan selesai yang tidak didukung. Diagnostik memakai label tetap. Broker merekonsiliasi usage sebelum Council memvalidasi konten, serta mempertahankan timeout, pembatalan, hard cap, dan pencegahan duplikat. [Kontrak provider](../v6/PROVIDER_COMPATIBILITY_AND_ACCOUNTING.md)

## Verifikasi anggaran

Estimasi adalah ukuran payload serialisasi ditambah 64 dan batas output yang benar-benar dikirim. Reservasi menambah headroom 1.024. Setiap pengiriman menguji total yang sudah dibebankan ditambah reservasi panggilan baru terhadap batas 16.384 token.

| Peran | Batas output | Estimasi | Reservasi | Dibebankan | Total saat diperiksa broker |
| --- | ---: | ---: | ---: | ---: | ---: |
| MacroAnalyst | 1.024 | 1.586 | 2.610 | 1.694 | 2.610 |
| StructureAnalyst | 1.024 | 1.510 | 2.534 | 1.694 | 4.228 |
| PredictionAnalyst | 1.024 | 1.448 | 2.472 | 1.694 | 5.860 |
| RiskReviewer | 1.024 | 1.404 | 2.428 | 1.694 | 7.510 |
| ChallengerProposer | 2.048 | 2.884 | 3.908 | 1.862 | 10.684 |
| Evaluator | 1.024 | 1.444 | 2.468 | 1.694 | 11.106 |
| ReflectionArchivist | 1.024 | 1.343 | 2.367 | 1.694 | 12.699 |

Mock browser menyelesaikan satu siklus dengan tujuh permintaan dan 12.026 token dibebankan. Puncak pemeriksaan reservasi menyisakan 3.685 token. Enam opini memiliki 468 token reasoning per respons. Proposal memiliki 650 token reasoning. Jika usage absen pada ketujuh respons fixture tersebut, jumlah seluruh reservasi akan mencapai 18.787 token. Broker sudah memblokir permintaan keenam karena 16.420 token akan terpakai. Tidak ada kenaikan anggaran sesi. Panggilan tanpa data usage mempertahankan reservasinya.

## Regresi Cloud

Suite penuh berjalan dalam 159,691 detik dengan semua flag wajib aktif. Dari 345 tes, 330 lulus, 15 dilewati, dan nol gagal atau error. Chromium sistem 156.0.8078.79 dipakai melalui Playwright 1.65.3 pada Python 3.13.18 karena unduhan Chrome for Testing diblokir oleh aturan jaringan Cloud. Skip terdiri dari lima cek NautilusTrader terisolasi, lima cek RC10 terisolasi, satu engine opsional, satu artefak Chronos, satu workbook revisi, dan dua tes khusus Windows. Alur Terminal terautentikasi, UI pengaturan output, mock tujuh peran, serta pemeriksaan browser wajib Linux lulus. Gateway loopback tanpa rincian reasoning juga menyelesaikan tujuh peran dengan `max_completion_tokens` dan menyimpan pengaturan setelah restart.

Regresi awal menemukan assertion lama yang mengharapkan `ValueError` untuk model tidak dikenal. Tes kini memeriksa kode `response_unexpected_model` dan regresi penuh dijalankan ulang.

## Penerimaan yang tersisa

Ikuti langkah PowerShell dan Edge pada runbook. Setelah regresi mock lulus dan tersedia otorisasi terpisah, jalankan satu sesi 9Router dengan pengaturan yang dicantumkan di sana. Cocokkan status semua tahap serta ledger token dan biaya sebelum menyatakan lulus. [Runbook Windows](../v6/MISSION_27_RUNBOOK.md) · [Bukti historis dan perbaikan](../v6/MISSION_27B_EVIDENCE.json)
