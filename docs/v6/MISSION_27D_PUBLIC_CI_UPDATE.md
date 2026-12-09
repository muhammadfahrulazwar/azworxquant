# Mission 27D — Pembaruan snapshot CI dari cabang privat

> **Historis / tidak aktif sejak 9 Desember 2026.** Pemilik memilih repository `azworxquant` sebagai satu-satunya repository pengembangan dan CI aktif. Jangan menerapkan prosedur ini untuk pembaruan rutin CI, jangan menyinkronkan snapshot lama atau mengubah lisensi. Gunakan `.github/workflows/ci.yml` di repository utama. Prosedur di bawah dipertahankan untuk audit historis.

Cabang pengembangan privat adalah sumber kerja. Snapshot CI publik hanya menampung file yang masuk manifest tinjauan. Hasil CI snapshot berlaku untuk digest itu. Penerimaan real-provider Mission 27B tetap pending.

## Buat dan verifikasi snapshot

1. Mulai dari checkout privat bersih pada commit yang disetujui. Bandingkan isi dengan artefak terakhir dan tinjau asal, hak, serta kebutuhan CI setiap penambahan atau perubahan. Perbarui `release/ci/reviewed-files.json` hanya untuk file yang ditinjau. Rekam hash dan tujuan relatif setiap file. Simpan laporan operasional di repositori privat.
2. Stage perubahan yang sudah ditinjau dan jalankan pemeriksaan guard. Buat dua ZIP di path kosong di luar checkout, memakai interpreter dan lingkungan yang sama.

   ```sh
   python tools/check_release_privacy.py --staged
   python tools/build_public_candidate.py --profile ci /path/outside-checkout/azworxquant-ci.zip
   python tools/build_public_candidate.py --profile ci /path/outside-checkout/azworxquant-ci-rebuild.zip
   cmp /path/outside-checkout/azworxquant-ci.zip /path/outside-checkout/azworxquant-ci-rebuild.zip
   sha256sum /path/outside-checkout/azworxquant-ci.zip
   ```

3. Ekstrak ke direktori kosong. Tinjau daftar ZIP dan diff snapshot terhadap snapshot publik terakhir. Periksa tidak ada histori, konfigurasi akses privat, binaries, bobot, artefak penelitian atau file data historis. Jalankan Gitleaks lokal dengan redaksi penuh dan TruffleHog `--no-verification --no-update`. Periksa lampiran, identitas dan provenance secara manual. Simpan kategori dan hitungan tanpa nilai temuan.
4. Untuk verifikasi lokal, buat repo baru dalam hasil ekstraksi. Stage hanya isi ZIP, lalu jalankan `python tools/check_ci_snapshot.py`, guard tracked, Actionlint dan regresi. Gunakan profil paper, fixture sintetis, konfigurasi browser wajib, dan wheel yang dipin. Catat cek supply chain yang belum selesai, serta jalur yang skip.
5. Minta persetujuan eksplisit untuk SHA-256 artefak yang tepat, cakupan hak distribusi dan identitas commit. Penamaan lokal yang digunakan saat tinjauan adalah `AzworxQuant CI <ci@example.invalid>`. Ini identitas peran nonpersonal untuk peninjauan, dengan konfirmasi pemilik sebelum publikasi. Perubahan pada satu byte membatalkan persetujuan lama.

## Setelah persetujuan artefak pertama

Buat repositori terpisah `azworxquant-ci` pada ruang yang dipilih pemilik. Gunakan hanya GitHub-hosted Ubuntu dan Windows standar. Commit awal diturunkan dari ekstraksi arsip yang disetujui dan identitas yang disetujui. Pertahankan atribusi pihak ketiga dan README tentang cakupan hak. Dorong hanya branch dari repositori snapshot baru. Jalankan CI pada kedua OS dengan Python 3.12 dan 3.13, lalu catat ID run dan digest snapshot secara privat.

Untuk pembaruan, salin hanya pohon arsip yang disetujui ke checkout `azworxquant-ci`, hapus file lama yang memang dikeluarkan oleh diff yang ditinjau, dan commit pada riwayat snapshot itu. Pertahankan pemisahan histori. Jangan gunakan secrets atau artifacts untuk memindahkan source privat, jangan menambahkan kredensial checkout privat, dan jangan konfigurasi mirroring atau sinkronisasi otomatis.
