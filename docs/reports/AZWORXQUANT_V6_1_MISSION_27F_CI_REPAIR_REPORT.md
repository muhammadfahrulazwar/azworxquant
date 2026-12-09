# Mission 27F — Perbaikan CI GitHub-hosted dan kompatibilitas lintas platform

**Status terkini** — CI aktif dikonsolidasikan di repository utama publik; penerimaan matriks langsung masih pending. Penerimaan real-provider Mission 27B tetap **PENDING**. Bagian historis berikut mendokumentasikan skenario snapshot sebelum keputusan konsolidasi.

## Investigasi run awal

Konektor GitHub menyediakan log asli kedelapan job run 48197912442 dari commit publik `f849eeaf1debc1af24dc88acb50c5d3c5501a892`. Semua job berjalan pada runner standar GitHub Actions. Enam job gagal di langkah unittest. Empat job Browser dan Parity melewati pemeriksaan OSV, parity analitik, parity kas dan sinyal, serta validasi aset grafik sebelum menjalankan suite penuh. Tidak ada blokir tagihan yang teramati. [Run GitHub Actions](https://github.com/muhammadfahrulazwar/azworxquant-ci/actions/runs/48197912442)

| Lane dan OS | Lulus per versi | Skip | Gagal | Error |
| --- | ---: | ---: | ---: | ---: |
| Foundation Ubuntu | 295 | 48 | 0 | 3 |
| Browser dan Parity Ubuntu | 331 | 15 | 0 | 0 |
| Foundation Windows | 275 | 47 | 11 | 13 |
| Browser dan Parity Windows | 312 | 13 | 10 | 11 |

Tiga skenario Mission 22B mengimpor `uvicorn` langsung. Dua skenario HTTP loopback memerlukan FastAPI dan Uvicorn. Skenario pengaturan provider Edge juga memerlukan Playwright dan Windows. Pemeriksaan dependensi dan platform kini berjalan sebelum impor. Foundation tetap minimal. Lane Browser dan Parity memakai lockfile dengan hash dan menandai dependensi wajib sebagai kegagalan bila tidak tersedia.

Log Windows mencatat bentuk pendek `C:\Users\RUNNER~1\AppData\Local\Temp\…` di samping ejaan panjang direktori runner. Beberapa traceback berhenti pada `safe_file()` ketika membaca artefak makro dan IPC broker. Perbandingan lama menolak setiap perbedaan ejaan antara path masukan dan hasil resolusi, termasuk normalisasi direktori Windows. Perbaikan memvalidasi komponen root, menolak symlink dan titik reparse yang terlihat dari metadata, lalu menggunakan root kanonis untuk membaca satu nama file lokal. Pemeriksaan containment, file reguler, batas ukuran, direktori data historis privat, integritas dan provenance tetap berlaku. Uji regresi mencakup traversal, path absolut, nama perangkat Windows, alternate data stream, batas ukuran, redirect direktori, serta variasi ejaan path pada Windows.

Traceback Windows lain memperlihatkan checkpoint cache yang tidak dipakai, siklus yang berhenti tanpa hasil, dan satu `StopIteration` ketika tes mencari tahap Council. Gejala ini muncul pada jalur pembacaan artefak dan pemulihan sesi yang sama. Log awal membuktikan kegagalan di `safe_file()` untuk subset tes. Atribusi gejala lain dan konfirmasi perbaikannya masih memerlukan run Windows dengan revisi ini. [Hasil per job dan skip](../v6/MISSION_27F_CI_EVIDENCE.json)

## Verifikasi privat di Cloud

| Pemeriksaan pada Linux | Python 3.12.14 | Python 3.13.5 |
| --- | --- | --- |
| Discovery Foundation | 297 lulus, 52 skip | 297 lulus, 52 skip |
| Discovery dengan Chromium wajib | 333 lulus, 16 skip | 333 lulus, 16 skip |
| Empat modul dengan pemilihan browser wajib, diuji ulang | 22 lulus | 22 lulus |
| Parity analitik serta parity kas dan sinyal | 2 lulus | 2 lulus |
| Regresi isolasi path | 2 lulus, 1 khusus Windows | 2 lulus, 1 khusus Windows |

Nol kegagalan dan error pada suite di atas. Pengujian negatif terpisah mengonfirmasi bahwa penghapusan dependensi Terminal dari lane yang mewajibkannya menghasilkan kegagalan eksplisit. Instalasi hash-pinned dan pemeriksaan konsistensi paket lulus pada kedua interpreter. OSV lulus untuk 24 pin yang berlaku pada Linux menurut aturan pemeriksa dependensi. Unduhan dan verifikasi hash untuk 24 wheel Windows x64 lulus per versi Python dari Linux. Pengujian perilaku NTFS dan Microsoft Edge tetap memerlukan runner Windows.

Workflow mempertahankan matriks delapan job pada runner standar dengan izin `contents: read`. Skenario browser wajib memilih Chromium Playwright di Linux atau Edge di Windows. Empat skenario lama juga mengikuti pemilihan wajib tanpa fallback. Ringkasan job memuat alasan skip per tes. Artefak diagnostik memuat ID tes, status, dan alasan skip. Traceback lengkap tetap tersedia di log job. Pemeriksaan privasi, hash snapshot, OSV dan parity tetap berjalan.

Skip yang disengaja pada lane browser Linux mencakup engine native terisolasi, bukti Chronos lokal, workbook resmi, dan tiga tes khusus Windows. Lane Foundation juga melewati cakupan yang memerlukan paket Terminal, Playwright, analitik, inteligensi, atau kandidat opsional. Alasan per tes tercatat di bukti terstruktur.

## Kandidat publik yang menunggu persetujuan

Dua build terpisah dengan exporter yang sama menghasilkan byte identik. ZIP memuat 162 file dengan 161 digest verifikasi internal. SHA-256 ZIP `e2ce16a449e1faf8c4a4b354f3be094e8e0398508574b79bcdf7ce60c3076399`.

Diff lengkap terhadap snapshot publik awal mencakup sembilan file yang berubah dan satu file baru, tanpa penghapusan atau perubahan mode file lama. Perubahan mencakup workflow, resolver artefak, enam modul tes, manifest internal, dan skrip ringkasan tes baru. Notice dan lisensi Lightweight Charts identik dengan baseline. Snapshot memuat source, fixture sintetis, konfigurasi CI, dan dokumen publik yang diizinkan oleh manifest, tanpa histori Git, laporan operasional privat, data historis, bobot model, atau lisensi proyek baru.

Guard privasi, integritas arsip, Actionlint 1.7.12, Gitleaks 8.30.1 dengan redaksi penuh, dan TruffleHog 3.100.1 dengan verifikasi eksternal dimatikan lulus. Kedua pemindai kredensial menghasilkan nol temuan. Ekstraksi diuji ulang dengan runner tes CI pada Foundation Python 3.12 dan Browser dan Parity Python 3.13.

Pemilik perlu menyetujui SHA-256 ini, cakupan hak distribusi, dan atribusi commit snapshot `AzworxQuant CI <ci@example.invalid>`. Setelah persetujuan, prosedur Mission 27D berlaku untuk publikasi ke repo snapshot terpisah, verifikasi 8 dari 8 job dan alasan skip pada GitHub Actions, serta pencatatan tautan hasil di repo privat. [Prosedur pembaruan snapshot](../v6/MISSION_27D_PUBLIC_CI_UPDATE.md) · [Bukti terstruktur](../v6/MISSION_27F_CI_EVIDENCE.json)

## Konsolidasi CI repository utama — 9 Desember 2026

Pemilik memilih `muhammadfahrulazwar/azworxquant` sebagai satu-satunya repositori pengembangan dan CI aktif serta mengubah visibilitasnya menjadi publik. Tidak ada lisensi proyek baru. Persetujuan dan prosedur snapshot pada bagian historis tidak lagi menjadi prasyarat CI utama; repo snapshot lama dipertahankan tanpa sinkronisasi lanjutan. Ini bukan audit ulang privasi seluruh riwayat publik atau persetujuan redistribusi baru.

- Commit `711bcac` memperluas browser wajib menjadi empat kombinasi Linux/Chromium dan Windows/Edge pada Python 3.12 dan 3.13, dengan hash dependensi, OSV, parity sintetis, ringkasan skip, dan artefak diagnostik tersanitasi. Foundation minimal, kandidat, intelligence, security, serta isolated engine dipertahankan.
- Run [48230154756](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48230154756) pada saat pencatatan: 15 lulus, 1 gagal, 1 belum selesai dari 17 job. Chromium kedua versi dan Edge Python 3.13 lulus. Candidate Windows 3.12 gagal pada fixture `test_loopback_gateway_slow_success_and_session_bounded_timeout`: `sent.wait(5)` false.
- Commit `faad760` memisahkan event fixture untuk respons lambat dan permintaan kedua, memberi waktu setup Windows untuk deadline tes, serta tetap memeriksa durasi timeout dan reservasi. Tidak mengubah timeout produksi, budget, atau aturan keamanan.
- Run perbaikan [48230735746](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48230735746) dan [isolated engine 48230735757](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48230735757) adalah bukti penerimaan langsung; matriks pada saat pencatatan masih berjalan (2/17 job lulus). Isolated engine pada commit workflow sebelumnya lulus [48230154610](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48230154610). Status penerimaan CI utama **PENDING** sampai seluruh 17 job utama dan satu isolated engine lulus pada revisi yang relevan.
- Mission 27B real-provider tetap **PENDING**; tidak ada inferensi nyata, perubahan gate historis, merge atau Mission 28. PR #2 tetap draft.

