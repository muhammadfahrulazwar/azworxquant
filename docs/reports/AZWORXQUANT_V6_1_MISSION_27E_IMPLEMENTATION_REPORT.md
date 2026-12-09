# Mission 27E — Aktivasi CI publik

**Status: snapshot dipublikasikan. CI hosted gagal secara keseluruhan.** Pemilik menyetujui publikasi snapshot `azworxquant-ci.zip`, mengonfirmasi hak atas source, kontribusi, dan fixture sintetis, serta menyetujui atribusi `AzworxQuant CI <ci@example.invalid>`. Persetujuan ini hanya berlaku untuk arsip dengan SHA-256 `b2ce6dfdf387493363660a2ce803922c87d7704ae1d95e84bb76a71b50c5505a`.

## Verifikasi sebelum publikasi

- SHA-256 arsip dan integritas ZIP cocok. Seluruh 161 file dan mode Git dibandingkan langsung dengan arsip. Guard privasi menghasilkan nol temuan, manifest memverifikasi 160 file tercatat, dan workflow snapshot lulus Actionlint.
- Ekstraksi standar pada checkout review 27D tidak memulihkan bit executable. Ekstraksi baru memulihkan semua mode dari ZIP dan menghasilkan root commit `f849eeaf1debc1af24dc88acb50c5d3c5501a892` dengan atribusi yang disetujui. Riwayat lokal hanya berisi satu commit, tanpa remote. Perbedaan commit terhadap review 27D berasal dari mode file yang dikembalikan sesuai ZIP.
- Lisensi upstream Lightweight Charts cocok dengan digest yang dipin. Atribusi pihak ketiga dipertahankan. Tidak ada lisensi proyek baru. Berdasarkan konfirmasi pemilik dan cakupan arsip ini, tidak ditemukan blocker redistribusi tambahan untuk snapshot yang disetujui.

## Publikasi dan hasil GitHub Actions

Kendala awal adalah HTTP 403 `Resource not accessible by integration` saat pembuatan repo. Setelah operator membuat repo kosong dan memberi akses, snapshot didorong ke branch `main` pada repository publik `muhammadfahrulazwar/azworxquant-ci`. API GitHub memverifikasi root commit `f849eeaf1debc1af24dc88acb50c5d3c5501a892`, nol parent, dan tree `8ad66189d6687113913660698fe3e15c4b5ba396` yang cocok dengan pohon lokal.

Run **48197912442** dipicu oleh push dan mencapai status akhir **failure**. Semua delapan job berjalan pada runner standar grup `GitHub Actions`.

| Job | Ubuntu 3.12 | Ubuntu 3.13 | Windows 3.12 | Windows 3.13 |
| --- | --- | --- | --- | --- |
| Foundation | Gagal | Gagal | Gagal | Gagal |
| Browser dan parity referensi | Lulus | Lulus | Gagal | Gagal |

Keempat job foundation lulus pemeriksaan privasi, manifest, doctor, dan replay. Kegagalan terjadi pada langkah `python -m unittest discover -s tests -v`. Reproduksi terpisah pada venv lokal Python 3.12 dan 3.13 tanpa dependensi opsional mencatat 346 tes, 295 lulus, 48 skip, dan tiga error karena `uvicorn` tidak tersedia. Ini menunjukkan masalah konfigurasi yang dapat direproduksi secara lokal. Data langkah hosted saja belum membuktikan rincian masing-masing error.

Keempat job browser lulus instalasi hash-pinned, pemeriksaan dependensi dan OSV, parity analitik, parity sinyal dan kas, serta verifikasi aset grafik. Dua job Ubuntu menyelesaikan suite browser wajib. Dua job Windows gagal pada langkah suite `unittest` setelah chart diverifikasi, sehingga kelulusan browser Windows belum terverifikasi. Pemilihan Edge dilewati pada Linux dan instalasi Chromium dilewati pada Windows sesuai kondisi workflow. API GitHub menyediakan status job dan langkah. Unduhan log rinci ditolak oleh host penyimpanan log dalam Cloud, sehingga jumlah dan alasan skip per tes hosted serta penyebab rinci kedua kegagalan Windows belum dapat diverifikasi. Tidak ada kendala penjadwalan atau penolakan tagihan yang teramati. Tidak ada perubahan pada snapshot yang telah disetujui. [Run GitHub Actions](https://github.com/muhammadfahrulazwar/azworxquant-ci/actions/runs/48197912442) · [Bukti terstruktur](../v6/MISSION_27E_HOSTED_EVIDENCE.json)

Repositori pengembangan tetap privat. PR #2 tetap terbuka dan draft. Penerimaan real-provider Mission 27B tetap **PENDING**. Mission 28 belum dimulai.
