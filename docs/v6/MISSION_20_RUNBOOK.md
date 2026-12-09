# Mission 20 — Runbook Strategy Research Lab

## Batch offline dan pengukuran

Dari checkout V6 dengan CPython 3.12 atau 3.13, jalankan workspace baru untuk mengukur eksekusi yang belum tersimpan. Jalur CLI memakai supervisor dan worker offline yang sama dengan Terminal.

```sh
python -m tools.run_mission20_lab --workspace /tmp/aq20-demo
python -m tools.run_mission20_lab --workspace /tmp/aq20-demo
python -m tools.run_mission20_lab --workspace /tmp/aq20-alt --lookbacks 3 8 --dip-cents 12
```

Perintah pertama menyimpan 93 trial, tiga fold dan satu episode dalam SQLite. Perintah kedua memakai hasil yang sudah diverifikasi. Workspace baru dengan setting yang sama memberi ID batch dan payload numerik yang sama. ID job dan telemetry dapat berbeda. JSON CLI memuat waktu batch, waktu pemrosesan candle/fitur, throughput, ukuran database dan peak RSS worker bila didukung. Profil biaya untuk setiap trial dan replay fills ada di `experiments.sqlite` pada direktori job. `memory.sqlite` berisi Council, episode, dan lesson terverifikasi.

## Terminal

Pakai venv dan asset grafik yang sudah dipin. Dari launcher Mission 18 pilih **Strategy Research Lab**, pilih kombinasi lookback dan entry dip, lalu **Run synthetic batch**. Setelah selesai pilih **Load verified result**. Fold chart dan tabel stres dapat dipilih terpisah. Tabel training memperlihatkan skor sebelum setting dibekukan. Catatan Council bersumber dari trial development. [Launcher dan aset grafik](MISSION_18_RUNBOOK.md)

Endpoint terautentikasi adalah `GET /api/v1/strategy-lab`, `POST /api/v1/strategy-lab/jobs`, dan `GET /api/v1/strategy-lab/jobs/{job_id}`. Body POST hanya memuat `lookbacks`, `dip_cents`, `features`, `max_runs`, `wall_seconds`, `memory_mib`, dan `concurrency`. Gunakan origin, sesi dan header yang disyaratkan Terminal. Default adalah lookback 3/5/8, dip 20 sen, tiga fitur opsional, maksimum 96 run, 20 detik, 256 MiB dan satu worker. Anggaran diatur melalui API, sementara UI membatasi kombinasi dan fitur. Pemeriksaan memori OS aktif pada Cloud Linux.

## Verifikasi

```sh
python -m pip install --only-binary=:all: --no-deps --require-hashes \
  -r requirements-v6-terminal.txt -r requirements-v6-browser.txt \
  -r requirements-v6-analytics.txt -r requirements-v6-intelligence.txt \
  -r requirements-phase02-candidate.txt
python -m pip check
python -m playwright install chromium
AQ_REQUIRE_TERMINAL=1 AQ_REQUIRE_ANALYTICS=1 AQ_REQUIRE_INTELLIGENCE=1 AQ_REQUIRE_BROWSER=1 \
  AQ_REQUIRE_CANDIDATES=1 AQ_LIGHTWEIGHT_BUNDLE=/path/to/bundle.js AQ_LIGHTWEIGHT_LICENSE=/path/to/LICENSE \
  AQ_STRATEGY_SCREENSHOTS=/tmp/aq20-screenshots python -m unittest discover -s tests -v
```

Cloud memakai Python 3.13 untuk suite wajib sesuai wheel browser yang tersedia dan pin Mission 19. Tes browser membuka FastAPI loopback nyata, mengirim batch, memeriksa tabel dan grafik, lalu menyimpan dua viewport. Startup dibandingkan dengan checkout Mission 19 pada mesin yang sama, dari spawn launcher sampai URL login tersedia. Gunakan workspace baru, path bundle dan lisensi identik, dan tujuh pengulangan berselang-seling untuk mereproduksi pengukuran.

Riset hanya memakai quote sintetis dan holdout tetap tertutup. Data asli memerlukan tiga gate admisi terpisah. Publikasi usia RC10 pada 10 Desember 2026 pukul 10:08:15.108030 WIB tidak memberi persetujuan dataset atau pin.

## CI self-hosted

Setup runner x64 Windows dan Ubuntu, label repo, workflow manual, batas sumber daya, dan prosedur pembersihan tersedia di [runbook self-hosted](SELF_HOSTED_CI_RUNBOOK.md).
