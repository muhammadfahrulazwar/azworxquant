# Mission 21 — Runbook Research Orchestrator

## Terminal

Jalankan launcher loopback dari [runbook Terminal](MISSION_18_RUNBOOK.md). Buka **Research Orchestrator**, isi tujuan, pilih mode Council dan sumber wajib, lalu klik **Start synthetic session**. Gunakan **Session progress** untuk melihat status, siklus selesai dan alasan berhenti. Riwayat berada pada workspace Terminal yang sama. Klik ID sesi untuk memeriksa checkpoint, opini, parameter, evaluasi dan episode. Grafik memakai bundle lokal yang sudah ditinjau.

Default adalah tiga siklus, tiga batch, satu worker, batas waktu 25 detik, batas RAM 256 MiB pada OS yang mendukung, maksimum 21 request mock dan 16.384 token. Anggaran biaya selalu nol. Batch adalah satu konfigurasi S3 dengan 87 trial lintas tiga fold dan skenario eksekusi, termasuk S0, S1 dan S2. Jumlah siklus aktif juga dibatasi oleh kombinasi parameter yang diizinkan.

Pilih **Cancel session** ketika sedang antre atau berjalan. Pembatalan aktif diteruskan ke worker. Worker memeriksa permintaan pembatalan sebelum stage, trial, dan panggilan mock. Supervisor dapat menghentikan worker jika melewati masa tenggang. Kondisi ini dilaporkan sebagai pembatalan job, dengan checkpoint terbaru yang berhasil disimpan.

Setelah proses Terminal terputus, buka kembali workspace yang sama dan pilih **Resume session** pada job yang berstatus `interrupted_by_restart` atau `terminal_stopped`. Batas waktu worker dicatat sebagai stop tanpa tombol resume. Sesi yang berhenti karena bukti, anggaran atau pembatalan hanya dapat diikuti dengan sesi baru.

## API

- `POST /api/v1/orchestrator` menerima konfigurasi JSON bertipe. Daftar peran dan route mock tersedia melalui parameter `routes` dan `fallback_roles`. `provider_request_budget` berlaku untuk setiap provider, dan `request_budget` berlaku untuk seluruh sesi.
- `GET /api/v1/orchestrator/{job_id}` mengembalikan status job dan checkpoint terverifikasi. Status `completed` pada job berarti worker menyimpan receipt. Lihat stage `terminal` untuk hasil riset sebenarnya.
- `POST /api/v1/orchestrator/{job_id}/resume` menerima objek kosong untuk melanjutkan sesi yang terputus.
- `GET /api/v1/jobs` menampilkan riwayat. `POST /api/v1/jobs/{job_id}/cancel` mengajukan pembatalan.

Gunakan cookie sesi, Origin loopback yang tepat dan header `X-AQ-Local: 1` untuk POST. File operator terdiri atas `jobs.sqlite`, `orchestrator.sqlite`, `experiments.sqlite`, dan `memory.sqlite`. Simpan satu direktori workspace utuh bila mengarsipkan sesi.

## Demonstrasi dan verifikasi

```sh
python -m tools.run_mission21_orchestrator --output /tmp/aq21-demonstrations
```

Pakai direktori baru di luar checkout. CLI demonstrasi menulis delapan trace, artefak SQLite dan ringkasan hash. Skenario D menyuntikkan proposal terlarang pada batas produksi proposal. F menghentikan eksekusi setelah batch disegel dan sebelum checkpoint eksperimen disimpan. G menulis permintaan pembatalan setelah checkpoint fitur. Injeksi uji hanya tersedia di harness offline tersebut.

Jalankan suite dari [runbook Mission 20](MISSION_20_RUNBOOK.md) dan tetapkan `AQ_ORCHESTRATOR_SCREENSHOTS` ke folder untuk tangkapan Chromium desktop dan mobile. `AQ_PLAYWRIGHT_CHANNEL=msedge` tetap opsional di Windows. Tidak ada permintaan provider nyata atau admisi data historis dalam jalur ini.
