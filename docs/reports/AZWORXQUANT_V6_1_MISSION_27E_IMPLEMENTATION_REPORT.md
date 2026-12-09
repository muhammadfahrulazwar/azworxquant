# Mission 27E — Aktivasi CI publik

**Status: terblokir pada pembuatan repositori.** Pemilik menyetujui publikasi snapshot `azworxquant-ci.zip`, mengonfirmasi hak atas source, kontribusi, dan fixture sintetis, serta menyetujui atribusi `AzworxQuant CI <ci@example.invalid>`. Persetujuan ini hanya berlaku untuk arsip dengan SHA-256 `b2ce6dfdf387493363660a2ce803922c87d7704ae1d95e84bb76a71b50c5505a`.

## Verifikasi sebelum publikasi

- SHA-256 arsip dan integritas ZIP cocok. Seluruh 161 file dan mode Git dibandingkan langsung dengan arsip. Guard privasi menghasilkan nol temuan, manifest memverifikasi 160 file tercatat, dan workflow snapshot lulus Actionlint.
- Ekstraksi standar pada checkout review 27D tidak memulihkan bit executable. Ekstraksi baru memulihkan semua mode dari ZIP dan menghasilkan root commit `f849eeaf1debc1af24dc88acb50c5d3c5501a892` dengan atribusi yang disetujui. Riwayat lokal hanya berisi satu commit, tanpa remote. Perbedaan commit terhadap review 27D berasal dari mode file yang dikembalikan sesuai ZIP.
- Lisensi upstream Lightweight Charts cocok dengan digest yang dipin. Atribusi pihak ketiga dipertahankan. Tidak ada lisensi proyek baru. Berdasarkan konfirmasi pemilik dan cakupan arsip ini, tidak ditemukan blocker redistribusi tambahan untuk snapshot yang disetujui.

## Kendala GitHub dan status workflow

Integrasi mengidentifikasi akun `muhammadfahrulazwar`, tetapi menolak pembuatan repo baru melalui GraphQL `createRepository` dan REST GitHub HTTP 403 dengan pesan *Resource not accessible by integration*. Browser Cloud menampilkan halaman login GitHub. Pemeriksaan repo tujuan mengembalikan HTTP 404 dalam konteks akses ini.

Snapshot belum dipublikasikan. Tidak ada run ID, hasil job hosted, alasan skip hosted, atau pembatasan tagihan yang teramati. Foundation, browser wajib, pemeriksaan advisori, kontrol keamanan, dan parity pada Ubuntu dan Windows untuk Python 3.12 dan 3.13 menunggu job hosted. Hasil Cloud dari Mission 27D tetap merupakan bukti lokal.

Langkah operator yang diperlukan adalah membuat `muhammadfahrulazwar/azworxquant-ci` sebagai repository publik kosong tanpa README awal, .gitignore, atau lisensi proyek, lalu memberi integrasi akses hanya ke repository baru. Setelah itu, verifikasi tujuan masih kosong dan publik, dorong hanya root commit yang cocok dengan arsip, dan pantau workflow push sampai seluruh job mencapai status akhir. Catat run ID, hasil langkah, alasan skip, dan kendala penjadwalan atau tagihan yang teramati.

Repositori pengembangan tetap privat. PR #2 tetap terbuka dan draft. Penerimaan real-provider Mission 27B tetap **PENDING**. Mission 28 belum dimulai.
