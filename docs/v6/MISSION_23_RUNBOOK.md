# Mission 23 — Runbook CPI publik BLS

Jalankan dari checkout dengan CPython 3.12 atau 3.13. Simpan workspace di luar repo. Perintah akuisisi meminta satu seri resmi serta kalender CPI dan menyimpan respons di `macro-bls.sqlite`. Key dan langganan tidak diperlukan.

```sh
python -m tools.run_mission23_macro acquire --workspace /tmp/aq23-terminal
python -m tools.run_mission23_macro read --workspace /tmp/aq23-terminal
```

HTTP 429 dan timeout pada permintaan seri menghentikan perintah. Kegagalan kalender dilaporkan tanpa menghapus seri yang sudah diperoleh. Jalankan kembali secara manual setelah pembatasan berakhir. Arsipkan SQLite bersama checksum untuk verifikasi kembali. Perubahan nilai pada capture berikutnya menambah riwayat revisi, sementara nilai yang sama tetap memakai vintage lama.

Luncurkan Terminal dari workspace yang sama mengikuti [Runbook Mission 18](MISSION_18_RUNBOOK.md). Buka **Macro Intelligence** lalu lihat **Official U.S. Bureau of Labor Statistics CPI**. Tabel menampilkan UTC, Asia/Jakarta, dan zona perangkat jika berbeda. Jadwal dan akuisisi memiliki kolom terpisah. Kolom publikasi nilai hanya diisi jika vintage tepat dapat dibuktikan. Jalur saat ini menandai nilai sebagai deskriptif. Fixture sintetis tetap berada pada panel tersendiri.

Endpoint loopback terautentikasi `GET /api/v1/macro/public` mendukung parameter `as_of` dengan offset ISO 8601. Omit parameter untuk snapshot terkini. MacroAnalyst dapat meninjau nilai pada preview deterministik deskriptif. Sesi sintetis selaras menerima status eligibilitas saja setelah restart Terminal dengan capture lokal. Observasi publik tidak dijadikan input replay atau LLM eksternal.

Untuk verifikasi suite Cloud, gunakan variabel wajib di [Runbook Mission 20](MISSION_20_RUNBOOK.md). Tempatkan artefak Chronos Mission 22 di luar checkout sebelum memberi path pada `AQ_M22_CHRONOS`. Set `AQ_M23_BLS` ke database capture resmi untuk pengujian browser dan `AQ_M23_SCREENSHOTS` ke folder tangkapan. Tanpa capture lokal, tes menggunakan respons kontrak yang dikendalikan dan tidak menghubungi BLS.

```sh
python -m unittest discover -s tests -p 'test_v6_mission23.py' -v
```

Zona IANA `America/New_York` diperlukan ketika membaca kalender. Di Cloud Linux tersedia dari basis data zona sistem. Penerimaan Windows dan Microsoft Edge dilakukan di jalur verifikasi lokal terpisah.
