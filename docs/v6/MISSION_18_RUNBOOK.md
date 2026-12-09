# Mission 18 — Runbook Research Terminal

## Jalankan terminal

Dari checkout V6, siapkan venv CPython 3.12 atau 3.13. Aset chart dan Apache license berasal dari distribusi Lightweight Charts 5.3.0 yang dipakai workflow browser. Launcher memeriksa SHA-256 kedua file sebelum menyajikannya. Tanpa keduanya, tabel tetap tersedia dan chart ditandai unavailable.

### Linux

```sh
python3 -m venv /tmp/aq-terminal-venv
/tmp/aq-terminal-venv/bin/python -m pip install --only-binary=:all: --no-deps --require-hashes -r requirements-v6-terminal.txt
/tmp/aq-terminal-venv/bin/python -m pip check
AQ_TERMINAL_PYTHON=/tmp/aq-terminal-venv/bin/python ./tools/launch_terminal.sh \
  --workspace "$HOME/aq/terminal" \
  --bundle /path/to/lightweight-charts.standalone.production.js --license /path/to/LICENSE
```

### Windows PowerShell

```powershell
python -m venv "$env:LOCALAPPDATA\AzworxQuant\terminal-venv"
$env:AQ_TERMINAL_PYTHON = "$env:LOCALAPPDATA\AzworxQuant\terminal-venv\Scripts\python.exe"
& $env:AQ_TERMINAL_PYTHON -m pip install --only-binary=:all: --no-deps --require-hashes -r requirements-v6-terminal.txt
& $env:AQ_TERMINAL_PYTHON -m pip check
.\tools\launch_terminal.ps1 --workspace "$env:LOCALAPPDATA\AzworxQuant\terminal" --bundle C:\aq\bundle.js --license C:\aq\LICENSE
```

Pakai `--no-browser` untuk mencetak URL lokal sekali pakai tanpa membuka browser. Simpan URL itu untuk sesi lokal sendiri. Buka URL tersebut di browser pada komputer yang sama. Sesudah login, reload di browser yang sama memakai cookie sesi. Restart launcher untuk token baru. Port default 8788 dapat diganti dengan `--port`. Hentikan dengan Ctrl+C. Launcher Windows disediakan dan wheel target diperiksa; eksekusi PowerShell/Windows belum dapat diuji dari Cloud Linux.

Research Workspace menawarkan Backtest, Offline council, dan Baseline forecast. S0/S1 tersedia pada reference dan NautilusTrader 1.231.0 jika paket opsional terpasang. S2 hanya untuk reference dan riset sintetis. Council memakai observasi S1 development. Terminal menampilkan queued, running, stage, completed, failed dan cancelled. Gunakan **Load verified result** setelah selesai. Pilihan identik yang masih aktif atau telah selesai menggunakan job sebelumnya. Batas workspace 128 job, dengan maksimal empat job aktif/menunggu. Jika perlu membuat sesi baru, hentikan server, arsipkan workspace lama secara lokal dan gunakan direktori baru.

## Sambungkan bukti yang sudah ada

- `--evidence-root /path/to/synthetic-export` membaca snapshot SQLite yang telah ditutup. Nama file tetap `simulation.sqlite`, `experiments.sqlite`, `memory.sqlite` dan `forecast.sqlite`. Sertakan hanya file yang dimiliki dan diizinkan operator. Untuk hasil Chronos-Bolt Mission 16, salin jurnal benchmark tersegel yang sudah selesai sebagai `forecast.sqlite`. Terminal hanya memproyeksikan hasil development. Histori council memerlukan bukti eksperimen yang menunjuk observasi development sintetis terverifikasi.
- `--analytics-root /path/to/aq17-lab --analytics-id SHA256` memuat `benchmark-SHA256.json` Mission 17 dan mencocokkan manifest dataset. Diagram Data Engine Lab memakai hasil benchmark yang tercatat. Terminal tidak menjalankan ulang benchmark skala besar.
- `--provider-config /path/to/gateway.json` membaca profil Gateway v2. Buka Provider Settings dan pilih **Validate saved configuration** setelah perubahan lokal. Key hanya memakai environment server. Profil tetap kompatibel dengan custom endpoints, alias dan routing. Browser tidak mengedit key atau menyalakan inference external.

## API dan verifikasi

OpenAPI tersedia melalui `GET /api/v1/openapi.json` setelah login. Schema statis tersedia dalam repo. `POST /api/v1/session` menjalankan handshake. POST memerlukan origin `http://127.0.0.1:PORT`, `X-AQ-Local: 1`, dan content type JSON. `POST /api/v1/jobs` memakai empat field typed `kind`, `dataset`, `strategy`, `engine`. Status, log, pembatalan dan hasil tersedia dengan ID yang diterbitkan server.

```sh
AQ_REQUIRE_TERMINAL=1 AQ_REQUIRE_ANALYTICS=1 AQ_REQUIRE_INTELLIGENCE=1 AQ_REQUIRE_BROWSER=1 \
  AQ_LIGHTWEIGHT_BUNDLE=/path/to/bundle.js AQ_LIGHTWEIGHT_LICENSE=/path/to/LICENSE \
  python -m unittest discover -s tests -q
```

Tidak ada deployment publik. Browser dan daemon memakai loopback. Gate usia publikasi, persetujuan pemilik, dan bukti native ditampilkan terpisah; job terminal tetap hanya sintetis. Tenggat RC10 adalah 10 Desember 2026 pukul 10:08:15.108030 WIB.

[Kontrak OpenAPI](MISSION_18_OPENAPI.json) · [ADR keamanan dan dependency](ADR-0003-loopback-research-terminal.md)
