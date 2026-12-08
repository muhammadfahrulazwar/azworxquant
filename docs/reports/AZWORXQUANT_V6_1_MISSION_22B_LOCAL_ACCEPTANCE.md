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
