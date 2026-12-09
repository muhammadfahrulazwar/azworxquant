# ADR V6-0006 — State machine riset di SQLite

Status diterima untuk sesi sintetis Mission 21.

Gunakan state machine internal dan worker offline Terminal. Hanya satu sesi berjalan per supervisor. Lock SQLite per sesi juga mencegah dua worker mengerjakan sesi yang sama saat proses supervisor berganti. Job Terminal menyimpan status operator. Checkpoint SQLite menyimpan sejarah transisi riset dan hash berantai. Registry dan ledger Strategy Lab menyimpan identitas eksperimen dan hasil numerik. Episodic memory menyimpan pelajaran dengan referensi batch dan trial.

Tahap boot berjalan sekali, lalu tahap siklus berjalan berurutan. Status gagal atau bukti wajib yang tidak tersedia menuju terminal. Hanya keputusan akhir siklus yang dapat kembali ke deliberasi. Setiap checkpoint yang selesai memiliki mode, waktu, status, error, hash input berantai, hash output dan peak RSS jika OS mendukungnya. Stage yang sedang diproses mempunyai record pending. API memeriksa hash sebelum menampilkan jejak dan memverifikasi batch dan episode saat job berakhir.

Penerbitan batch dan episode memakai identitas konten. Bila batch selesai tetapi checkpoint belum terbit, recovery memverifikasi batch dan memakai cache. Bila deliberasi mock masih pending setelah terputus, recovery mencatat `uncertain_provider_attempt` tanpa percobaan ulang. Konfigurasi dan reset anggaran membutuhkan sesi baru yang dimulai operator. Hash menjadi pemeriksaan konsistensi lokal dan tidak menggantikan autentikasi atau tanda tangan arsip eksternal.

Orkestrasi menambah nol dependensi wajib. Statistik ramalan memakai kandidat bawaan Forecasting Lab pada bar dari fixture sesi yang sama. Chronos dan macro independen tetap memakai jalur masing-masing sampai bukti yang kompatibel tersedia. Lihat inventaris untuk alasan menunda framework eksternal. [Inventaris framework](MISSION_21_FRAMEWORK_INVENTORY.md)
