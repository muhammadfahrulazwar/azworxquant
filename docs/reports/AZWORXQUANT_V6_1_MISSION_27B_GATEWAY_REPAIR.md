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

## Regresi Windows pada e22139c

Pada 9 Desember 2026 WIB, suite penuh pada `e22139c183bf5908cfa31274e17e336b357d2c9d` menjalankan 345 tes dalam 303,501 detik. Sebanyak 331 lulus, 14 dilewati, dan nol gagal atau error. Microsoft Edge 158.0.4370.61 diwajibkan melalui Playwright. Tes pengaturan provider di Edge, siklus mock tujuh peran, kategori respons terpotong, timeout, pembatalan dan rekonsiliasi lulus. Suite memakai venv Python 3.13.17 baru, instalasi wheel dengan hash yang dipin, `pip check` lulus, dan bundle serta lisensi Lightweight Charts yang cocok dengan digest runbook.

## Penerimaan 9Router pada e22139c — FAIL

Setelah regresi lulus, satu sesi pengembangan sintetis terotorisasi dijalankan di Edge. Discovery mengonfirmasi combo `azworxquant` pada 9Router 0.5.128. Katalog lokal mencatat tarif nol untuk 11 anggota pool. Harga OpenCode mencantumkan seluruh anggota dan selector `oc/jev-1.13-free` sebagai model gratis. 9Router tetap mengelola seleksi dan fallback Smart Router. [Harga OpenCode](https://opencode.ai/docs/console/models/#pricing)

Profil menggunakan `max_tokens` dengan 1.024 token untuk opini Council dan 2.048 untuk proposal, headroom 1.024 per panggilan, timeout Gateway 60 detik, deadline sesi 120 detik, batas tujuh permintaan, 16.384 token dan USD 0. Batas satu siklus dan satu eksperimen tetap berlaku.

| Peran | Estimasi | Reservasi | Dilaporkan dan dibebankan | Reasoning termasuk dalam total | Diagnostik |
| --- | ---: | ---: | ---: | ---: | --- |
| MacroAnalyst | 1.628 | 2.652 | 1.383 | 244 | `success` |
| StructureAnalyst | 1.552 | 2.576 | 1.283 | 180 | `success` |
| PredictionAnalyst | 1.490 | 2.514 | 1.348 | 283 | `success` |
| RiskReviewer | 1.446 | 2.470 | 1.266 | 215 | `success` |
| ChallengerProposer | 2.926 | 3.950 | 1.969 | 462 | `response_invalid_schema` |

Kelima respons berasal dari model `subq-savant-1.4-free` dan cocok satu per satu dengan ledger 9Router. Broker membukukan 7.249 token, termasuk 1.384 token reasoning. 9Router mencatat USD 0 pada kelima baris. Respons chat tidak memuat biaya. Latensi broker kumulatif 33,305 detik dan durasi sesi 35,051 detik.

Sesi `31714745b0944578a256456c5f979d2a` berhenti pada ChallengerProposer dengan kategori tersanitasi `response_invalid_schema`. Respons tersebut mencatat 784 token completion terhadap batas 2.048. Bukti tidak mengidentifikasi field atau aturan proposal spesifik yang gagal. Evaluator dan ReflectionArchivist tidak dipanggil. Tahap proposal, validasi, eksperimen, evaluasi, kritik, dan refleksi belum tercapai. Terminal mencatat job selesai secara administratif dengan nol siklus selesai. Satu entri histori diverifikasi setelah reload di Edge dan pembukaan ulang SQLite secara read-only. AzworxQuant tidak mengulang permintaan.

[Runbook Windows](../v6/MISSION_27_RUNBOOK.md) · [Bukti historis, regresi, dan penerimaan](../v6/MISSION_27B_EVIDENCE.json)

## Reliabilitas proposal setelah c9485d3

Panggilan historis kelima mengembalikan 784 token completion dari batas 2.048, termasuk 462 token reasoning. Kategori saat itu hanya `response_invalid_schema`, sehingga bukti tidak menunjukkan aturan schema yang gagal. Perbaikan ini mengurangi ukuran kontrak jawaban dan menguji berbagai kegagalan dengan mock.

- `ai_gateway.py` menyusun prompt dan contoh JSON lengkap dari kontrak yang juga dipakai validator. Kandidat yang tersedia ditandai `c1`, `c2`, dan seterusnya. Sitasi memakai `e1`, `e2`, dan seterusnya. Scope mempertahankan parameter kandidat, referensi bukti, dan memori pengembangan sintetis, dengan ringkasan kecil untuk menafsirkan sitasi.
- `research_intelligence.py` meneruskan pilihan dan alasan asli dari provider. Kegagalan kontrak menghentikan Council. Trace menyimpan pasangan field dan kategori tanpa nama field asing, input provider yang ditolak, atau teks reasoning internal.
- `orchestrator.py` memeriksa ulang pilihan dan sitasi, mencocokkan alasan dengan opini ChallengerProposer, dan mengambil parameter dari grid yang telah disaring. Proposal teknis dibentuk dari template server dan diverifikasi ulang sebelum eksperimen. Trace menyimpan model, provider, sitasi yang telah dipetakan dan alasan asli. Checkpoint lama tetap memakai validator legacy. Respons provider baru memakai kontrak ringkas.
- Pemilihan kandidat berasal dari provider. Alasan kosong, sitasi yang tidak diketahui, dan kandidat di luar grid menghentikan sesi tanpa substitusi. Mock sengaja memilih kandidat kedua untuk membuktikan bahwa Orchestrator menjalankan pilihan AI. Model, route, pricing, dan batas request tetap mengikuti konfigurasi yang disetujui.

Regresi Cloud mencatat 331 lulus dan 15 skip dari 346 tes dalam 171,953 detik, dengan browser wajib lulus pada Chromium 156.0.8078.79. Jalur broker dengan completion berat reasoning menyelesaikan tujuh peran, memilih kandidat kedua, dan menyelesaikan satu siklus hingga refleksi. Totalnya 12.026 token dibebankan dengan puncak reservasi dan pembebanan sebelumnya 12.699 dari 16.384 token. Jalur penolakan browser berhenti pada permintaan kelima saat sitasi tidak dikenal, sebelum proposal, validasi, dan eksperimen. Tes loopback juga memverifikasi `max_completion_tokens` dan route combo otomatis. [Bukti mesin](../v6/MISSION_27B_EVIDENCE.json)

### Regresi Windows pada 18f2cf0

Suite penuh Windows dengan Microsoft Edge wajib **lulus**. Dari 346 tes, 332 lulus, 14 dilewati, dan nol gagal atau error dalam 303,826 detik. Dependensi yang dipin, zona `America/New_York`, serta digest bundle dan lisensi chart terverifikasi. Pada percobaan awal, locator Playwright `moving-average` cocok dengan dua sel di dua tabel yang sah. Assertion kini dibatasi pada panel benchmark forecast. Kode aplikasi tetap pada `18f2cf0`.

Artefak mock menunjukkan ChallengerProposer memilih `c2` dan parameter yang dijalankan sesuai dengan kandidat kedua. Alasan, referensi bukti yang dipetakan, provider, dan model cocok dengan proposal tersimpan. Validasi, eksperimen, evaluasi, kritik, dan refleksi selesai. Skenario penolakan berhenti pada `response_invalid_schema` dengan Field `evidence_ids` dan Issue `unknown_reference`. Eksperimen tidak dimulai pada skenario penolakan. Siklus mock yang berhasil membebankan 12.026 token dengan puncak pemeriksaan 12.699 dari anggaran 16.384. [Runbook Windows](../v6/MISSION_27_RUNBOOK.md) · [Kontrak dan diagnostik](../v6/PROVIDER_COMPATIBILITY_AND_ACCOUNTING.md)

### Penerimaan provider nyata pada 18f2cf0 — FAIL

Pada 9 Desember 2026 WIB, operator menyambungkan Terminal Edge dengan kunci sesi lokal. Combo `azworxquant` pada 9Router 0.5.128 tetap memakai Smart Router dan fallback bawaan. Katalog lokal dan harga OpenCode mengonfirmasi 11 anggota pool berbiaya nol serta selector `oc/jev-1.13-free`. Pengaturan 9Router dipertahankan. [Harga OpenCode](https://opencode.ai/docs/console/models/#pricing)

Satu sesi pengembangan sintetis memakai `max_tokens` dengan batas output 1.024 untuk Council dan 2.048 untuk proposal. Headroom per permintaan 1.024, timeout Gateway 60 detik, deadline sesi 120 detik, batas tujuh permintaan, 16.384 token, USD 0, satu siklus, dan satu eksperimen. Sesi `889d966e71354e119f9dbe82f51678ea` berhenti setelah 12,324 detik pada MacroAnalyst. Kategori tersanitasi adalah `response_truncated`. Field `finish_reason` dan Issue `length` berasal dari pemetaan langsung pada adapter. Diagnostik schema proposal tidak berlaku karena ChallengerProposer belum dipanggil.

Permintaan tunggal memilih `subq-savant-1.4-free` secara otomatis. Broker mencatat estimasi 1.628, reservasi 2.652, penggunaan dan pembebanan 2.113 token, serta latensi 10.927,619 ms. Baris 242 di ledger 9Router cocok dengan 1.089 token prompt dan 1.024 token completion, seluruh completion dilaporkan sebagai reasoning. 9Router mencatat biaya USD 0. Respons tidak menyertakan biaya.

Initialization, provenance, observations, features, macro, dan forecast selesai. Nol dari tujuh peran Council selesai. Pemilihan kandidat nyata, pemetaan sitasi, validasi proposal, eksperimen, evaluasi, kritik, dan refleksi belum tercapai. Setelah reload di Edge, histori memuat satu job dengan alasan berhenti `response_truncated` dan nol siklus selesai, sesuai SQLite yang dibuka ulang secara read-only. Tidak ada percobaan ulang otomatis. Terminal sementara ditutup setelah verifikasi.

[Bukti lengkap](../v6/MISSION_27B_EVIDENCE.json)

## Status penerimaan setelah Mission 27C

Penerimaan real-provider Mission 27B tetap **PENDING**. Hasil percobaan di atas merupakan bukti historis. Mission 27C hanya menjalankan audit lokal, regresi sintetis, dan pemeriksaan browser dengan mock. [Laporan Mission 27C](AZWORXQUANT_V6_1_MISSION_27C_IMPLEMENTATION_REPORT.md)
