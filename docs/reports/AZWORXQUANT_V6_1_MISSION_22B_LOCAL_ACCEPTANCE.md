# Mission 22B — Acceptance lokal Windows

Baseline `6558ecfdf0f9339079d7024a647e623b31cb14da` pada `feature/v6-integration-mvp`.

## Provider dan alur riset

Terminal terautentikasi di Edge terhubung ke 9Router lokal dan menyimpan profil `http://127.0.0.1:20128/v1` dengan combo `azworxquant`. Sesi `19e2b8e6027c446c9e863673852a0449` memakai fixture XAU/USD sintetis selaras, satu siklus, satu eksperimen, tujuh permintaan, 16.384 token, dan batas biaya nol. Batas waktu sesi disetel ke 30 detik dalam rentang yang tersedia di Terminal.

| Pemeriksaan | Bukti lokal |
| --- | --- |
| Discovery | `/models` menampilkan combo `azworxquant`. |
| Inferensi nyata | 9Router mencatat OpenCode `tinsel-alpha-free`, status `ok`, 238 token prompt, 45 token completion, dan biaya tercatat nol. |
| Council | Broker mencatat satu reservasi sebesar 1.132 token dan nol nano-USD. Council menolak respons `MacroAnalyst` dengan `invalid_response`. |
| Proposal dan eksperimen | Tidak dijalankan. Checkpoint terminal mencatat nol siklus selesai. |
| Histori | Edge menampilkan sesi dan alasan berhenti. SQLite menyimpan checkpoint dan reservasi. |
| Admisi | Ketiga gate historis tampil `CLOSED` di Orchestrator. |

Payload respons asli tidak disimpan. Catatan 9Router mengidentifikasi model upstream, sedangkan profil Terminal saat percobaan hanya menerima ID respons `azworxquant`. Profil combo loopback sekarang dapat mengenali daftar ID respons upstream yang disetujui operator. Validator tetap menolak model di luar daftar, respons tidak lengkap, dan proposal di luar grid. Perbaikan kompatibilitas ini diuji dengan provider loopback.

## Regresi dan restart

Regresi Mission 22B menggunakan provider HTTP loopback dengan respons sintetis. Tes menuntut tujuh respons valid, ID model upstream yang disetujui, proposal valid, satu tahap eksperimen yang selesai, dan histori yang tetap terbaca setelah restart. Startup offline memulihkan URL dan combo. API key tetap mengikuti masa hidup proses dan tidak disimpan di profil gateway.

Pada restart launcher PowerShell dengan workspace yang sama, Edge kembali menampilkan URL, combo dan histori sesi. Kolom API key kosong dan Terminal menampilkan `offline-only` sebelum autentikasi ulang. Konfigurasi lokal kemudian disimpan kembali dengan ID respons yang berasal dari 18 anggota combo, termasuk format ID tanpa prefiks, `oc/` dan `opencode/`.

Regresi Windows menggunakan Python 3.13.17, Microsoft Edge, dan aset grafik dengan hash terverifikasi. Penemuan penuh `python -m unittest discover -s tests -v` menjalankan 307 tes dengan 280 lulus, 23 skip, tiga error pelepasan lock workspace, dan satu kegagalan tampilan memori. Setelah penanganan teardown Windows diperbaiki, 33 tes terfokus lulus. Cakupannya meliputi seluruh Mission 22B, seluruh suite Gateway Mission 15, dan empat kasus dari penemuan penuh yang sebelumnya gagal.

Acceptance provider nyata masih terbuka. Batas risiko dan admisi historis tetap berlaku.

## Tindak lanjut dari `401615f`

Owner mengizinkan satu siklus tambahan dengan maksimal tujuh permintaan, 16.384 token, satu eksperimen, dan biaya nol. Router tetap bertanggung jawab atas pemilihan model. Permintaan gagal tidak boleh dicoba ulang.

- **Biaya.** Katalog lokal 9Router mencatat tarif nol untuk 17 dari 18 anggota combo. Entri `oc/union-alpha` masih diiklankan oleh 9Router dan tidak memiliki tarif dalam katalog lokal maupun tabel harga OpenCode saat pemeriksaan. Owner mengizinkan penyaringan anggota berdasarkan tarif gratis yang terverifikasi. [Harga OpenCode Console](https://opencode.ai/docs/console/models/#pricing)
- **Pengulangan di upstream.** Pemeriksaan 9Router 0.5.128 yang terpasang menunjukkan bahwa strategi `smart` dapat meneruskan ulang payload yang sama ke model lain setelah kegagalan atau respons kosong. Jalur chat combo yang diperiksa tidak menerima pengaturan untuk menonaktifkan perilaku tersebut. Batas atomik Terminal tetap menghitung panggilan ke 9Router, sementara satu panggilan combo dapat memicu lebih dari satu percobaan upstream.
- **Hasil.** Siklus tambahan tertahan sebelum pengiriman. Filter harga saja belum memenuhi batas permintaan dan larangan pengulangan, sehingga konfigurasi combo tetap seperti semula. SQLite Terminal masih memuat satu sesi historis dan satu reservasi dari percobaan awal. Belum ada bukti provider nyata untuk tujuh peran, proposal, eksperimen, evaluasi, atau refleksi. Tahap berikutnya memerlukan route otomatis yang membatasi setiap panggilan ke satu percobaan upstream dan hanya memakai anggota dengan biaya terverifikasi nol.

### Regresi Windows akhir

Run pertama pada tindak lanjut menjalankan 307 tes dan menemukan satu kegagalan browser pada alur histori riset. Tombol Start dapat diklik saat halaman masih menunggu respons admisi dan pemasangan handler submit. Tombol kini menunggu inisialisasi itu dan pembacaan histori. Regresi browser menahan respons admisi untuk memeriksa status tombol, lalu menyelesaikan alur riset sintetis dan penggunaan ulang memori.

Run akhir `python -m unittest discover -s tests -v` dengan Python 3.13.17, Microsoft Edge, dan aset grafik terverifikasi menjalankan 307 tes dalam 212,470 detik. Hasilnya 284 lulus, 23 skip, nol gagal, dan nol error. Semua tes Mission 22B lulus. Skip mencakup engine terisolasi, dependensi analitik dan jaringan opsional, artefak Chronos, serta kemampuan symlink. Ketiga gate admisi historis tetap tertutup. [Bukti terstruktur](../v6/MISSION_22B_EVIDENCE.json)

## Percobaan dengan otorisasi routing baru

Owner mengizinkan pemilihan model, fallback, dan pengulangan internal 9Router. Batas tujuh permintaan berlaku pada panggilan Terminal ke 9Router. Nama combo dan strategi Smart Router tetap sama. Di dashboard 9Router, daftar upstream dibatasi menjadi 11 anggota dengan tarif nol pada katalog lokal dan tabel OpenCode. Model pemilih otomatis `oc/jev-1.13-free` tampil `Ready (Free)` dan tercantum gratis di OpenCode. Mode eksternal memakai batas sesi 120 detik dan timeout broker loopback 25 detik. [Harga OpenCode Console](https://opencode.ai/docs/console/models/#pricing)

Edge mengirim satu sesi XAU/USD sintetis `87c33e4d9de1476eb568df78c3e8dcbc` dengan satu siklus, satu eksperimen, tujuh permintaan, 16.384 token, dan batas biaya nol. Terminal melakukan satu panggilan untuk `MacroAnalyst` melalui `azworxquant` tanpa mengulang.

| Lapisan | Bukti |
| --- | --- |
| Terminal | Satu panggilan dengan latensi 4.537,688 ms dan reservasi 1.132 token. Batas agregat sesi tetap 16.384 token. |
| 9Router | Satu baris penggunaan upstream tercatat untuk `opencode/subq-savant-1.4-free`, dengan 1.094 token prompt, 386 token jawaban, status `ok`, dan biaya tercatat USD 0. Jumlah seluruh percobaan internal, penggunaan model pemilih, serta latensi upstream terpisah tidak tercatat. |
| Broker | Respons melaporkan 1.480 token, melampaui reservasi panggilan sebesar 348 token. Broker merekonsiliasi ledger ke 1.480, menandai overage, dan menghentikan Council dengan `provider_usage_overage` sebelum validasi opini. |
| Histori | Sesi tersimpan dan tampil kembali setelah reload Edge. Terminal mencatat nol siklus selesai. |

**Acceptance gagal secara fail-closed.** Enam peran berikutnya, validasi proposal, eksperimen, evaluasi, dan refleksi tidak dijalankan. Percobaan dihentikan setelah hasil tersebut. Ketiga gate historis tetap tertutup. [Bukti terstruktur](../v6/MISSION_22B_EVIDENCE.json)

Regresi Windows terfokus Mission 21, 22, dan 22B menjalankan 37 tes. Pada run awal, 35 lulus, satu skip karena artefak Chronos lokal tidak tersedia, dan satu error karena fixture uji runtime eksternal memakai dataset default. Fixture tersebut diperbaiki untuk memakai dataset selaras dan pengujian ulang kasusnya lulus.
