# Mission 27C — Audit privasi dan kesiapan rilis

**Putusan publikasi: NO-GO.** Arsip terpisah siap ditinjau secara privat. Publikasi memerlukan persetujuan pemilik untuk digest arsip yang tepat, persetujuan hak kontribusi dan fixture, pemilihan lisensi proyek, pemeriksaan notice, serta verifikasi CI hosted Linux dan Windows. Repositori privat dan PR #2 tetap dipertahankan. Penerimaan real-provider Mission 27B berstatus **PENDING**.

## Cakupan dan temuan

Baseline audit adalah `00027d4b81bc606df0f872ee66da108eb8d43ea7`. Pemeriksaan mencakup empat branch yang diiklankan remote, enam ref lokal, nol tag, 107 commit, 898 blob terjangkau, dan 331 file baseline. Pemeriksaan metadata commit dan isi file lokal menemukan identitas yang tidak perlu ikut ke rilis, email di metadata, path mesin, dan jejak operasional termasuk identitas sesi, konfigurasi lokal, serta metadata sumber riset. Dua screenshot historis diperiksa melalui struktur PNG dan OCR lokal. OCR dapat melewatkan teks visual dan kedua gambar dikecualikan dari arsip.

Gitleaks 8.24.3 memindai seluruh ref secara lokal. Enam deteksi historis terdiri dari empat literal fixture tes dan dua nilai referensi dokumen persetujuan sumber. TruffleHog 3.88.29 menemukan dua fixture URL yang sengaja memuat userinfo untuk menguji penolakan. Pemeriksaan dilakukan dengan verifikasi dan update jaringan TruffleHog dinonaktifkan. Keluaran bukti hanya menyimpan kategori dan hitungan. Kredensial nyata tidak teridentifikasi pada cakupan yang diperiksa.

Kandidat hasil ekstraksi dipindai ulang. Dua deteksi Gitleaks berasal dari bootstrap token sintetis untuk layanan loopback tes. Dua deteksi TruffleHog berasal dari fixture penolakan URL yang sama. Pola identitas operator dan path mesin tidak ditemukan di arsip. Deteksi mirip email dan token pada pola umum berasal dari sintaks fixture pengujian. Hasil ini bergantung pada cakupan detektor. Pemindaian tidak menjangkau ref yang tidak diiklankan, konten PR, log Actions, penyimpanan di luar checkout atau cadangan server.

## Sanitasi dan kontrol

- Kandidat dibangun dari allowlist indeks Git. README dan panduan keamanan kandidat memakai konteks umum. Riwayat Git, laporan privat, bukti operasional, screenshot lama, konfigurasi rahasia, bobot model, arsip pasar dan keluaran benchmark dikecualikan.
- Tujuh fixture sintetis cocok byte demi byte dengan baseline. Uji penolakan URL tetap tersedia. Path uji privasi memakai placeholder portabel. Teks atribusi upstream di source dipertahankan.
- Ignore rules dan guard staged serta CI membantu mencegah file kunci, database, snapshot lokal dan format rahasia umum masuk tanpa sengaja. Guard hanya mencetak kategori dan path. Gitleaks, TruffleHog, dan pemeriksaan manual tetap diperlukan untuk rilis.
- Arsip ZIP memuat 175 file teks, satu workflow hosted dengan izin baca, dan nol konfigurasi self-hosted. Dua build dari indeks yang sama identik byte demi byte. Kredit dan scope komponen eksternal dirangkum dalam [inventaris lisensi](../../release/THIRD_PARTY.md).

## Lisensi dan verifikasi

Lisensi Apache-2.0 direkomendasikan untuk dipertimbangkan bagi kode asli dengan kebutuhan lisensi permisif dan hibah paten eksplisit. MIT adalah alternatif jika pemilik mengutamakan kesederhanaan. Pemilihan lisensi belum dilakukan. Kandidat tidak mengemas wheel, Chromium, Lightweight Charts, engine native, model, atau dataset pihak ketiga. Chart diambil saat tes dan diverifikasi dengan digest upstream yang dipin. Metadata lisensi wheel dan inventaris lama belum mencakup audit penuh dependensi opsional, paket native, hak training model, dan hak redistribusi fixture.

Workflow hosted Linux dan Windows lulus Actionlint 1.7.7. Eksekusi Windows/Edge atas kandidat ini dan eksekusi di GitHub-hosted runners belum dilakukan. Audit tidak menjalankan inferensi, mengakses file historis privat, atau mengubah gate admisi. Rincian hasil dan batas verifikasi tercatat pada [bukti terstruktur](../v6/MISSION_27C_PRIVACY_EVIDENCE.json) dan [daftar periksa rilis](../../release/PUBLIC_RELEASE_CHECKLIST.md).

## Hasil regresi dan arsip

Baseline privat dan ekstraksi arsip masing-masing menjalankan 346 tes dengan browser wajib. Keduanya mencatat 331 lulus, 15 skip, dan nol gagal. Ekstraksi arsip selesai dalam 162,458 detik pada Python 3.13.18 dengan Chromium 156.0.8078.79. Skip meliputi engine atau artefak opsional, workbook revisi, PowerShell dan Edge khusus Windows. Suite mengeluarkan peringatan resource SQLite saat satu tes mock, dengan status akhir lulus.

Arsip review lokal bernama `azworxquant-v6.1-review-candidate.zip`. SHA-256 `01284cfbbe56ad02fe013f0595206a368790f76fd285ef34286431a7aeaee689`.
