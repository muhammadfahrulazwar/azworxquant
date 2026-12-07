# AzworxQuant V6.1 — Laporan Mission 07

7 Desember 2026. Implementasi normalisasi `06d4c7c412a5c8aba123a46aa586cb3e53e98f52`. [Draft PR #2](https://github.com/muhammadfahrulazwar/azworxquant/pull/2)

## Putusan

Normalisasi event-time selesai pada arsip yang sudah tersedia. Satu jam lolos aturan kualitas yang ditetapkan untuk artefak kandidat. Artefak masih menunggu persetujuan dan engine yang lolos review. Build kandidat terhenti saat resolusi dependensi. **Tidak ada backtest atau inferensi pada data pasar nyata.**

## Kualitas seluruh arsip

ZIP dan CSV diverifikasi ulang terhadap Mission 06. SHA-256 ZIP `34cfc9f2412e88ba345692077e952b4c34f17a011af0eb7b2fbac34165ec075f`, SHA-256 member CSV `cfe21e5e20070d99d611d55db87a581a0747ee1b1273601676484f86c1d7f758`. CSV dibaca streaming dengan buffer per tanggal yang dibatasi satu juta baris. Kap awal 600 ribu menghentikan percobaan pertama dan ditingkatkan untuk membaca arsip. Original ZIP dan CSV tidak diubah.

| Ukuran | Hasil |
| --- | ---: |
| Seluruh baris | 5.142.425 |
| Inversi antarbaris bersebelahan | 29.326 |
| Baris di bawah high-water mark event-time | 38.406 |
| Distribusi displacement | 38.406 baris pada 1.000 ms, sekaligus maksimum |
| Kelompok timestamp dengan quote berbeda | 722.257, mencakup 5.077.429 baris |
| Duplikat persis di luar kemunculan pertama | 396.702 |
| Baris invalid / crossed | 0 / 0 |
| Nilai bid/ask enam desimal | 10.284.850 |
| Gap >60 detik setelah pengurutan | 9, delapan dengan endpoint yang dilaporkan vendor dan satu belum diklasifikasi |

Cakupan event-time dari 1 November pukul 18:00 hingga 13 November 2026 pukul 16:59:59, EST tetap UTC−05:00. Delapan break vendor berdurasi 3.601–3.602 detik berdasarkan endpoint tick, dan gap 6–8 November berdurasi 176.401 detik serta konsisten dengan akhir pekan. Jadwal broker belum diverifikasi. Terdapat sepuluh jendela hari kerja pada cakupan yang diperiksa. Sisa November tidak tercakup dan penyebabnya belum ditentukan. Arsip belum memenuhi syarat 20 tanggal holdout.

## Normalisasi dan ketidakpastian

Aturan sebelum evaluasi memilih jendela hari kerja 09:00–10:00 EST pertama dengan cakupan tepi dan gap maksimum 60 detik, tidak ada row invalid/crossed pada hari sumber, displacement maksimum 2 detik dan porsi baris terlambat maksimum 5%. Inversi lintas tanggal, batas buffer atau hash tidak cocok menggagalkan pemrosesan. Harga dan timestamp mentah dipertahankan. Urutan stabil menggunakan event-time lalu ordinal CSV asli. Duplikat dipertahankan. Normalizer menulis sidecar ordinal dan manifest kualitas versi 1 ke direktori privat.

Jendela 2 November pukul 09:00–10:00 EST atau 14:00–15:00 UTC memenuhi aturan. Ada 32.375 baris, 367 baris terlambat, 689 baris berganti posisi dan gap internal maksimum 3 detik.

| Identitas | SHA-256 |
| --- | --- |
| Jendela sumber | `135165eac788595ebaf7a9c2b9116f5a768a7f40c27530eb70642477a85e98cc` |
| CSV normalisasi | `b0c40818a9267369172fca452197aca1fe0f0fc1b69dd5d59ea7c18bdfee4d72` |
| Sidecar ordinal | `063f855409fce8d4329aa6fba862f9cf58bf5a051a3fe0d59779e9e1a8df8429` |

Mengambil quote pertama versus terakhir dalam kelompok timestamp yang sama mengubah 3.498 kelompok. Segmen nonmenurun terpanjang berisi 1.248 baris dan 195 kelompok timestamp. Quote terakhir pada dua kelompok berubah saat segmen dibandingkan dengan normalisasi seluruh jendela. Pengukuran ini terbatas pada sensitivitas urutan quote. Urutan CSV asli menjadi tie-breaker deterministik. Urutan kedatangan real-time serta receipt timestamp tidak dapat dipulihkan dari data ini. Persetujuan impor harus mengikat SHA-256 CSV normalisasi melalui receipt terpisah Mission 06. Kandidat hasil turunan masih berstatus pending dan engine admission blocked.

## Presisi dan settlement

Adapter menambahkan kebijakan eksplisit native-exact untuk evaluasi RC10. Increment harga uji USD 0,000001, kuantitas dan step satu ounce, komisi USD 0,25 per fill. Mode ini membawa nilai Decimal sub-sen melalui saldo penelitian, menyimpan tick dan harga fill tanpa pembulatan sen, serta mencocokkan saldo independen dengan akun engine. Exact-cent tetap default. Broker tick size, lot size dan pembulatan kas belum diverifikasi. Harga sumber enam desimal tidak otomatis menunjukkan tick size broker.

Fixture S2 enam desimal menghasilkan BUY USD 2.002,260124 dan exit stop USD 2.000,910122. Saldo native dan perhitungan independen cocok pada USD 9.998,149998. Pembanding post-hoc yang membulatkan kedua notional per fill ke sen dengan half-even memberi P&L −USD 1,85, dibandingkan −USD 1,850002 pada mode native-exact. Pembanding tersebut mengisolasi efek settlement pada jalur fill yang sama. Pembulatan harga sebelum sinyal atau stop dapat mengubah jalur itu dan belum dievaluasi. Komisi tetap USD 0,50, dan kill switch menghasilkan nol fill. Ukuran posisi tidak diubah.

## Build dan keamanan

Pemeriksaan PyPI dan upstream belum menunjukkan rilis resmi yang menyelesaikan temuan native secara kompatibel. Commit dev yang diperiksa Mission 06 tetap menjadi pembanding dengan serde_json 1.0.154. V1 masih terikat fsspec 2026.2.0. Source patch V1 dan alternatif engine lain belum diuji karena jalur RC10 tereduksi masih merupakan kandidat utama.

Workflow GitHub Actions khusus mencoba build dari `09d9233f940a52eeba235063367dc3338cd15313` dengan toolchain pin upstream Rust 1.100.0 pada x86_64 Linux, CPython 3.13, default features dinonaktifkan, dan feature extension-module, arrow, high-precision. Patch terdefinisi dalam helper review. Cargo diminta meresolusi serde_json 1.0.157. Cargo menghentikan resolusi dengan exit 101 karena versi tersebut baru berumur delapan jam dan kebijakan build meminta minimum tiga hari. Pembatas dipertahankan. Tidak ada lock hasil baru, closure target, SBOM, wheel atau hash artefak kandidat. Bukti toolchain dan lisensi sumber tersedia di workflow. Data historis tetap di workspace privat. [Build review GitHub Actions](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47805305216) · [Inventaris lock RC10 sebelumnya](../v6/MISSION_04_RC10_INVENTORY.json)

## Verifikasi dan pekerjaan tersisa

Regresi lokal menjalankan 116 tes, 111 lulus dan 5 skip khusus RC10. Suite RC10 Mission 03–07 lulus 21/21. Ketujuh skenario paritas V1/RC10 tetap lulus pada wheel RC10 referensi. Hasil tersebut belum berlaku untuk source build yang terhenti. [Foundation CI](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47805789851) · [V6 CI](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47805789678)

Setelah pin melewati umur minimum tiga hari, jalankan ulang workflow build khusus. Sebelum membuka gate historis, verifikasi lock diff, closure target, licence notices, advisory, SBOM dan hash wheel, kemudian jalankan tujuh skenario paritas serta uji enam desimal dan penolakan risiko pada wheel tersebut. Reviewer dataset perlu mengikat approval ke checksum CSV normalisasi di atas dan menyetujui ketidakpastian tie-break serta asumsi settlement. Arsip tidak perlu diunduh kembali.
