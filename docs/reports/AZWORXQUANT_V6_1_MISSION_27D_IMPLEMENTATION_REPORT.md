# Mission 27D — Verifikasi kandidat CI publik

**Putusan publikasi: NO-GO.** Kandidat `azworxquant-ci` siap untuk tinjauan atas digest final. Belum ada otorisasi publikasi. Pemilik masih perlu mengonfirmasi hak publikasi source asli, kontribusi dan tujuh fixture sintetis, serta identitas commit awal. Visibility publik tunduk pada ketentuan platform. Keputusan pemilik adalah tidak memberi lisensi open-source proyek saat ini.

## Isi dan provenance

Baseline privat adalah `f2cb0c864f6e047e0c27302e3f4862a50efe3a12`. Export menggunakan kandidat 27C sebagai rujukan byte demi byte, lalu memilih subset source dan dependensi CI. Manifest privat memetakan file asal ke path tujuan dan hash. Manifest dalam arsip memuat hash file tujuan. Semua fixture cocok dengan kandidat 27C. Tinjauan lokal mengonfirmasi kontinuitas byte dan penggunaan fixture sintetis untuk tes. Hal itu belum menetapkan hak publikasi kode, kontribusi, atau fixture.

Workflow memakai Ubuntu dan Windows standar, Python 3.12 dan 3.13, izin baca, checkout tanpa kredensial tersimpan, batas waktu dan kontrol konkurensi. Cakupannya mencakup foundation, browser wajib, pemeriksaan lockfile dan advisori, serta parity sinyal, kas dan analitik sintetis. Referensi digest RC10 dan source pembanding disertakan oleh tes penolakan admisi. Engine native, paket model dan data historis dikecualikan. Lisensi dan atribusi Lightweight Charts dipertahankan. Bundle diambil pada saat tes melalui hash yang dipin. Tidak ada lisensi proyek baru. [Notice pihak ketiga](../../release/ci/THIRD_PARTY.md)

## Privacy dan hasil verifikasi

Token bootstrap statis pada tes diganti dengan nilai lokal yang dibuat per tes. Fixture penolakan URL tetap memeriksa userinfo tanpa password literal. Gitleaks dan TruffleHog lokal pada ekstraksi arsip final melaporkan nol temuan. Pemeriksaan manual masih mendapati satu string yang menyerupai format kredensial pada tes terkontrol. String tersebut hanya fixture uji dan tidak dicantumkan di laporan. Arsip mengecualikan hasil operasional, data pasar historis, informasi identitas operator, histori Git dan private runner.

OSV Cloud menolak koneksi melalui proxy dengan HTTP 403 sesudah pemeriksaan snapshot dan versi dependensi lokal. Pemeriksaan terpisah menggunakan GitHub Advisory Database berhasil untuk 25 kombinasi nama dan versi, tanpa advisory yang dikembalikan. Workflow tetap menjalankan pemeriksaan OSV pada GitHub-hosted runner. Eksekusi hosted Linux dan Windows, termasuk Edge dan hasil OSV pada runner, menunggu tahap berikutnya. Tidak ada klaim atas hasil CI branch privat dari hasil snapshot ini.

Repo lokal hasil ekstraksi memiliki satu root commit dengan identitas peran `AzworxQuant CI <ci@example.invalid>` dan tanpa remote. ZIP hanya memuat pohon kerja. Penerimaan Mission 27B real-provider tetap **PENDING**. Tidak ada inferensi, akses dataset historis privat, atau aktivitas trading. [Prosedur pembaruan](../v6/MISSION_27D_PUBLIC_CI_UPDATE.md)

## Artefak final

ZIP `azworxquant-ci.zip` berisi 161 file. Sebanyak 149 identik dengan 27C, delapan berubah dan empat baru. Dua build menghasilkan byte yang identik. SHA-256 `b2ce6dfdf387493363660a2ce803922c87d7704ae1d95e84bb76a71b50c5505a`.

Regresi penuh pada ekstraksi arsip menjalankan 346 tes per interpreter. Python 3.12.14 mencatat 331 lulus, 15 skip, dan nol gagal dalam 200,045 detik. Python 3.13.18 mencatat 331 lulus, 15 skip, dan nol gagal dalam 190,697 detik. Browser Chromium wajib dan dua cek parity sintetis lulus. Validasi hash wheel Windows x64 berhasil untuk 24 dependensi pada setiap versi Python. Ini pemeriksaan paket lintas platform, tanpa eksekusi Windows. Workflow lulus Actionlint 1.7.7. [Bukti terstruktur](../v6/MISSION_27D_CI_SECURITY_EVIDENCE.json)
