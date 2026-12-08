# Arsitektur V6.1

Alur replay menggunakan fixture CSV XAU/USD → parser UTC/Decimal → quote bid/ask NautilusTrader → agregasi bar bid M1/M5/M15. Strategi S0 atau S1 dan kebijakan risiko yang sudah ada menangani keputusan. Venue CASH sintetis menangani pencocokan dan biaya. Replay memeriksa hasil engine terhadap kas dan status posisi internal.

Agregator meneruskan bar tertutup ke pengamat struktur. Setiap timeframe menyimpan tiga bar berurutan dan level pivot terakhir per arah. Bar kanan mengonfirmasi pivot dan FVG. Penutupan melewati level mengonsumsi pivot dan mencatat BOS atau CHoCH menurut arah break sebelumnya. Wick yang menembus level dengan penutupan kembali mencatat sweep. Interval kosong mereset state struktur timeframe terkait. Pembentukan sinyal S1 tetap mengikuti EMA dan konteks bar tertutup.

Setelah replay sukses, CLI menyerialkan hasil dan event ke JSON dengan schema 1. SQLite menyimpan JSON dan SHA-256 menggunakan transaksi dan primary key unik. Pengulangan identik memakai baris yang sama. Arsip dibuka ulang setelah restart proses. Pencatatan meliputi seluruh hasil replay final dan belum mendukung resume order intra-run.

```bash
AQ_MODE=paper python -m azworxquant.v6.research /tmp/xau-research.sqlite
AQ_MODE=paper python -m azworxquant.v6.research /tmp/xau-research.sqlite --kill-switch
```

Gunakan venv wheel yang dijelaskan pada [panduan V6](README.md). Simpan SQLite di luar checkout. CLI memakai fixture bawaan. Kandidat RC10, referensi SMC dan repositori agen berada di luar lingkungan aktif. Audit hook CLI menolak koneksi socket Python. Isolasi native tetap bergantung pada lingkungan.

## Mission 15 — Universal AI Gateway

Konfigurasi v2 menambah registry sesi dengan profil immutable, rute per peran dan ledger request, token, serta biaya. Runtime mengekstrak hitungan dari bukti ledger development yang lolos verifikasi. Adapter hanya menerima proyeksi numerik tersebut. Ini mengurangi permukaan eksfiltrasi dibanding pengiriman objek riset lengkap. Satu sesi mempunyai satu set credential snapshot dan satu kunci cache unik. Jalur default tanpa konfigurasi tetap offline.

Transport langsung memilih satu alamat hasil resolusi yang telah dicek, mempertahankan verifikasi TLS terhadap hostname profil dan menolak redirect. Model eksternal harus berasal dari allowlist dan, bila discovery dikonfigurasi, hasil verifikasi model sesi. Mode berbayar memerlukan plafon penyedia, plafon sesi, tarif tervalidasi dan izin runtime eksplisit. Lihat [runbook Mission 15](MISSION_15_RUNBOOK.md).

## Mission 16 — Forecasting Lab

Benchmark menghasilkan forecast per origin dengan konteks M1 kausal, menyegel forecast dan merekonsiliasi outcome setelah inference selesai. Jurnal SQLite lama dan histori prediksi tetap dapat dibaca. Ringkasan benchmark tersegel mengikat daftar record yang menjadi populasinya. Jurnal dan gateway mencegah inference duplikat dalam sesi atau saat dua penulis berbagi file jurnal.

Kontrak deployment `numerical-forecast-v1` memakai profil Gateway v2, origin HTTPS disetujui, bearer dan budget atomik. Gateway mengizinkan hanya irisan development dari generator sintetis dengan manifest yang hash-nya dipin. Adapter lokal menggunakan model Chronos-Bolt Tiny p50 dengan kuantil dan runtime CPU yang sudah ditinjau. Forecasting Lab serta PredictionAnalyst memakai hasil untuk observasi riset. [Runbook Mission 16](MISSION_16_RUNBOOK.md)

## Mission 17 — Data Engine Lab

Tick sintetis diproyeksikan ke empat kolom int64. Publish Parquet per batch memakai helper immutable, dengan manifest sebagai penanda commit akhir. Hash logis mempertahankan urutan event dan ordinal sumber secara tepat. Polars memproses batch dan DuckDB hanya membaca Parquet dari snapshot lokal yang lolos hash. Kedua backend beroperasi sebagai sidecar. SQLite tetap menjadi sumber simulasi, Forecasting Lab dan jurnal riset.

Pemilihan backend analitik pada fixture simulasi memerlukan bukti candle setara dengan jalur Python referensi. Query partisi besar tidak memberi status admisi dan tidak memanggil AI Gateway. [ADR sidecar](ADR-0002-synthetic-analytical-sidecar.md) · [Runbook](MISSION_17_RUNBOOK.md)

## Mission 18 — Terminal riset lokal

FastAPI opsional membungkus ledger verified, panel startup, dan supervisor satu job sintetis. SQLite job terpisah menyimpan state dan log. Worker child terisolasi memakai fixture yang disetujui, reference/NautilusTrader, council deterministik, dan baseline Forecasting Lab. Panel bukti membuka model serta benchmark yang telah selesai melalui konfigurasi server lokal. Frontend tidak menerima path, skrip, atau SQL dari operator browser. [ADR](ADR-0003-loopback-research-terminal.md)

## Mission 19 — Macro Intelligence

Provider menghasilkan rilis ternormalisasi dengan Decimal, UTC, partisi, vintage, serta bukti publikasi terpisah. SQLite macro memakai batch atomik dan query waktu pengetahuan development. Fitur perubahan, MoM dan YoY exact lag, spread Treasury tenor sepadan, kesegaran, dan kelengkapan dihitung deterministik. MacroAnalyst menerima proyeksi sintetis dari data development dengan cutoff bar yang sudah tersedia. Terminal menampilkan fakta fixture, rumus dan ketidakpastian secara terpisah dari respons mock. [ADR macro](ADR-0004-offline-macro-intelligence.md) · [Runbook](MISSION_19_RUNBOOK.md)

## Mission 20 — Strategy Research Lab

Profil referensi eksperimen memakai candle, sinyal dan kebijakan risiko yang sudah ada dengan waktu fill eksplisit. Registry fitur dan konfigurasi yang dibatasi menjaga keputusan kausal dan eksperimen reproduksibel. Terminal menggunakan supervisor satu worker, registry batch SQLite atomik, dan journal episodic memory serta Council. Perbandingan antara baseline dan S3 memakai sesi dan stres yang sama, dengan pemilihan dari development yang lebih awal. [ADR](ADR-0005-bounded-strategy-research.md) · [Runbook](MISSION_20_RUNBOOK.md)

## Mission 21 — Research Orchestrator

Sesi dimulai oleh operator melalui Terminal dan dieksekusi oleh supervisor offline. Alur boot memverifikasi dataset, mengumpulkan observasi, lalu menyiapkan fitur, macro dan forecast. Siklus selanjutnya memanggil Council, membentuk dan memvalidasi proposal, menjalankan Strategy Lab, mengevaluasi numerik, mengkritik, menerbitkan memori dan memutuskan siklus berikutnya. Tahap penutupan menyimpan alasan berhenti. Checkpoint SQLite berantai dan lock memastikan recovery eksplisit. Pendapat model bersifat informatif dan validasi hanya menerima konfigurasi penelitian yang diizinkan. [ADR](ADR-0006-research-orchestrator.md) · [Runbook](MISSION_21_RUNBOOK.md)

## Mission 22 — Bukti riset selaras dan memori lintas sesi

Fixture selaras mengikat fingerprint resep market Strategy Lab dengan kalender macro sintetis baru. Envelope bukti mengikat sesi, konfigurasi, instrumen, timeframe, partisi development dan cutoff. Loader macro dan forecast memeriksa ketersediaan setiap observasi. Artefak Chronos dibuat oleh proses CPU offline yang terisolasi dan dimasukkan setelah verifikasi origin dan model. Baseline statistik dan Chronos mengevaluasi target yang sama.

Gateway memakai profil v2 melalui transport mock milik operator. Batas sesi dan provider diterapkan sebelum percobaan. Challenger dapat memilih parameter dari grid yang tersedia dengan referensi bukti sah. Proposal tetap advisory dan kandidat akhirnya divalidasi lagi sebelum Strategy Lab menerima parameter. Seleksi memori memakai jejak sesi asal, receipt, Experiment Registry, batch, episode, dan pelajaran tersegel. Council hanya melihat trial development yang sudah cocok. Hasil fold eksploratori tetap tersedia untuk inspeksi dan Museum of Failures. [Runbook](MISSION_22_RUNBOOK.md)
