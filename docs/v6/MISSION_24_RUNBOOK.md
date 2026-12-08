# Mission 24 — Runbook Economic Calendar dan Event Research

Jalankan dari checkout. Gunakan workspace BLS yang sudah ada untuk mempertahankan waktu serta sumber capture. Untuk workspace baru, perintah pertama mengambil CPI dan kalender. Perintah kedua mengambil satu workbook revisi resmi yang dipin. Jika workbook berubah, loader menolaknya sampai artefak baru ditinjau.

```sh
python -m tools.run_mission23_macro acquire --workspace /tmp/aq24-terminal
python -m tools.run_mission23_macro acquire-revision --workspace /tmp/aq24-terminal
python -m tools.run_mission23_macro read --workspace /tmp/aq24-terminal
```

Luncurkan Terminal loopback memakai workspace tersebut dan aset chart yang dipin. Pilih **Economic Calendar & Event Research**. Saring timeline berdasarkan state atau jenis bukti. **Upcoming releases** memuat jadwal, zona dan countdown. Chart memakai quote sintetis DGS2 dan hanya menampilkan window lengkap. Riwayat CPI berisi sumber, nilai dan vintage jika ada. Fixture-sourced research dan data publik memiliki penanda terpisah.

- `GET /api/v1/macro/events?as_of=...` memakai tanggal cutoff ISO 8601 dengan offset. Capture yang belum tersedia pada cutoff tidak memberikan nilai atau jadwal.
- `GET /api/v1/macro/event-research?windows=5&windows=15` memilih anggota unik dari −5, 0, +5, +15, +30, dan +60 menit. Default memakai semuanya. Metrik yang belum lengkap tidak dikalkulasi.
- Sesuaikan `AQ_M24_BLS` dengan capture yang berisi workbook dan `AQ_M24_SCREENSHOTS` dengan folder di luar repo. Gunakan variabel verifikasi browser dari [Runbook Mission 20](MISSION_20_RUNBOOK.md).

```sh
python -m unittest discover -s tests -p 'test_v6_mission24.py' -v
```

Cutoff sesi sintetis adalah 12 Januari 2026 pukul 15.03.30 UTC. Event DGS2 pada 14.06 UTC baru diketahui pada 14.09 UTC. Window +60 membutuhkan waktu 15.06 UTC, sehingga tidak menampilkan return di cutoff. Harga adalah midpoint pada quote di batas menit. Excursion diukur relatif terhadap midpoint awal window. Volatilitas memakai simpangan baku populasi perubahan antar sampel. Nilai tersebut deskriptif dan bukan bukti efek ekonomi. [Provenance](MISSION_24_RELEASE_PROVENANCE.md)
