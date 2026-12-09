# Mission 27 — Prosedur verifikasi

## Cloud dengan provider sintetis

Siapkan dependensi yang dipin, Chromium Playwright dan aset grafik terverifikasi menurut [Mission 20](MISSION_20_RUNBOOK.md). Dari root repositori, jalankan `python -m unittest discover -s tests -v` dengan `AQ_REQUIRE_TERMINAL=1`, `AQ_REQUIRE_ANALYTICS=1`, `AQ_REQUIRE_INTELLIGENCE=1`, `AQ_REQUIRE_CANDIDATES=1` dan `AQ_REQUIRE_BROWSER=1`. Jalur fixture regresi historis tersedia di [Mission 26](MISSION_26_RUNBOOK.md). Gunakan `AQ_M27_EVIDENCE` dan `AQ_M27_SCREENSHOTS` untuk menyimpan keluaran Mission 27 di luar checkout. Untuk menjalankan tes Mission 27 saja, gunakan `python -m unittest discover -s tests -p "test_v6_mission27.py" -v`. Transport sintetis aktif melalui injeksi tes atau server fixture loopback.

## Regresi Windows dan Microsoft Edge tanpa gateway

Gunakan PowerShell di root checkout, Python 3.13 x64, dan Microsoft Edge terpasang. Untuk baseline terintegrasi terbaru, gunakan `develop` (atau `main` setelah promosi) dan cocokkan SHA dengan commit yang hendak diuji. Blok Git di bawah ini adalah prosedur cabang historis Mission 27B; bila menguji `develop` atau `main`, ganti nama cabang secara konsisten. Jangan mengubah atau menghapus checkout lokal yang berisi perubahan belum disimpan.

```powershell
git fetch origin refs/heads/feature/v6-integration-mvp:refs/remotes/origin/feature/v6-integration-mvp
git switch feature/v6-integration-mvp
git merge --ff-only origin/feature/v6-integration-mvp
git rev-parse HEAD

$aqRoot = Join-Path $env:LOCALAPPDATA "AzworxQuant"
$aqVenv = Join-Path $aqRoot "m27b-repair-venv"
py -3.13 -m venv $aqVenv
$env:AQ_TERMINAL_PYTHON = Join-Path $aqVenv "Scripts\python.exe"
& $env:AQ_TERMINAL_PYTHON -m pip install --only-binary=:all: --no-deps --require-hashes -r requirements-v6-terminal.txt -r requirements-v6-browser.txt -r requirements-v6-analytics.txt -r requirements-v6-intelligence.txt -r requirements-phase02-candidate.txt
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed" }
& $env:AQ_TERMINAL_PYTHON -m pip check
if ($LASTEXITCODE -ne 0) { throw "Dependency check failed" }
& $env:AQ_TERMINAL_PYTHON -c 'from zoneinfo import ZoneInfo; print(ZoneInfo("America/New_York"))'
if ($LASTEXITCODE -ne 0) { throw "tzdata check failed" }

$aqAssets = Join-Path $aqRoot "v6_operator"
$env:AQ_LIGHTWEIGHT_BUNDLE = Join-Path $aqAssets "lightweight-charts.standalone.production.js"
$env:AQ_LIGHTWEIGHT_LICENSE = Join-Path $aqAssets "lightweight-charts.LICENSE"
if ((Get-FileHash $env:AQ_LIGHTWEIGHT_BUNDLE -Algorithm SHA256).Hash -ne "338a625ece52c5b85fb026e222dad5d0f365f745060afbfae96bda91636142e9") { throw "Chart bundle digest mismatch" }
if ((Get-FileHash $env:AQ_LIGHTWEIGHT_LICENSE -Algorithm SHA256).Hash -ne "70c9d5382506dd184465425c08a99ad9bd6d9ac1313c252968ba0b585e5ef823") { throw "Chart license digest mismatch" }

$env:AQ_PLAYWRIGHT_CHANNEL = "msedge"
$env:AQ_REQUIRE_BROWSER = "1"
$env:AQ_REQUIRE_TERMINAL = "1"
$env:AQ_REQUIRE_ANALYTICS = "1"
$env:AQ_REQUIRE_INTELLIGENCE = "1"
$env:AQ_REQUIRE_CANDIDATES = "1"
$env:AQ_M27_EVIDENCE = Join-Path $aqRoot ("m27b-evidence-" + [guid]::NewGuid())
$env:AQ_M27_SCREENSHOTS = Join-Path $env:AQ_M27_EVIDENCE "screenshots"
& $env:AQ_TERMINAL_PYTHON -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw "Windows regression failed" }
```

Jika aset belum tersedia, buat direktori `$aqAssets` dan unduh kedua file sebelum menjalankan perintah verifikasi hash di atas.

```powershell
New-Item -ItemType Directory -Force -Path $aqAssets | Out-Null
Invoke-WebRequest "https://unpkg.com/lightweight-charts@5.3.0/dist/lightweight-charts.standalone.production.js" -OutFile $env:AQ_LIGHTWEIGHT_BUNDLE
Invoke-WebRequest "https://unpkg.com/lightweight-charts@5.3.0/LICENSE" -OutFile $env:AQ_LIGHTWEIGHT_LICENSE
```

Untuk checkout yang belum memiliki branch lokal, gunakan `git switch --track origin/feature/v6-integration-mvp`. Regresi wajib mencakup siklus mock di Edge, output limit lama yang memotong JSON, serta alur timeout dan pembatalan. Sebelum menjalankan 9Router, periksa tiga artefak di `$env:AQ_M27_EVIDENCE`.

- `complete-cycle.json` mencatat tujuh peran, satu siklus selesai, validasi, eksperimen, dan refleksi. ChallengerProposer memilih kandidat kedua dan proposal menyimpan parameter, alasan, provider, model, dan referensi bukti yang sesuai.
- `proposal-field-diagnostics.json` mencatat jenis penolakan yang disimulasikan. `browser-proposal-rejection.json` mencatat `evidence_ids / unknown_reference` pada permintaan kelima. Sesi itu berhenti sebelum proposal dan eksperimen.
- `compatibility-budget.json` mencatat pembebanan dan puncak reservasi dalam batas 16.384 token.

Catat jumlah lulus dan skip beserta alasannya. Jika salah satu cek wajib gagal, simpan bukti lokal sebelum melanjutkan penerimaan.

## Penerimaan Windows dan 9Router setelah otorisasi terpisah

1. Setelah regresi lulus dan ada otorisasi baru untuk satu siklus sintetis, jalankan launcher dalam workspace baru. Gunakan Edge pada mesin Windows yang sama dan buka URL bootstrap yang dicetak launcher secara privat.

   ```powershell
   $aqWorkspace = Join-Path $aqRoot ("terminal-m27b-repair-" + [guid]::NewGuid())
   .\tools\launch_terminal.ps1 -Workspace $aqWorkspace -Port 8788 -AllowExternal -NoBrowser
   ```

2. Buka **AI Gateway → Advanced Settings**. Masukkan base URL loopback router yang sudah terpasang, misalnya `http://127.0.0.1:20128/v1`, dan gunakan kredensial yang sudah dimiliki operator hanya pada kolom sesi lokal. Pilih combo `azworxquant` sebagai route. Masukkan ID respons upstream yang sudah disetujui untuk combo tersebut dan verifikasi tarif nol untuk pool, selector, dan fallback. Biarkan routing internal combo dikelola 9Router.
3. Isi **Council output tokens** `1024`, **Proposal output tokens** `2048`, **Gateway output limit parameter** `max_tokens`, **Additional token capacity per request** `1024`, **Gateway timeout (seconds)** `60`, tier **Free**, dan biaya `0`. Pilih **Test Connection**, verifikasi route `azworxquant`, lalu pilih **Save & Connect**. Buka kembali panel untuk memeriksa bahwa nilai tersimpan.
4. Di **Research Orchestrator**, pilih **Evidence dataset → Aligned market, macro and forecasts** dan **Council mode → Authorized external AI**. Isi **Maximum cycles** `1`, **Experiment budget** `1`, **Request budget** `7`, **Token budget** `16384`, **Cost budget (nano-USD)** `0`, dan **Runtime limit (seconds)** `120`. Profil yang disimpan membatasi provider ke tujuh permintaan. Klik **Start synthetic session** sekali.
5. Penerimaan lulus jika ketujuh peran selesai, proposal tervalidasi, eksperimen dan refleksi selesai, histori menunjukkan satu siklus selesai setelah reload, dan penggunaan serta biaya cocok dengan ledger 9Router. Di **Council opinions** dan **Hypotheses and validation**, cocokkan alasan ChallengerProposer dengan proposal. Dari detail sesi, cocokkan `advisory.candidate_id` dengan parameter kandidat, `selection_provenance.cited_evidence` dengan referensi yang tersedia, serta provider dan model dengan catatan Council.
6. Simpan ringkasan tersanitasi per peran dengan route, model yang diizinkan, kategori diagnostik, latensi, estimasi, reservasi, usage termasuk reasoning, dan token yang dibebankan. Catat biaya router dan apakah biaya dilaporkan dalam respons. Jika ChallengerProposer ditolak karena schema, catat pasangan **Field** dan **Issue** di **Proposal validation diagnostics**. Jika sesi berhenti, periksa bahwa eksperimen belum dimulai bila validasi gagal, lalu rekonsiliasi ledger termasuk penggunaan upstream yang terlambat. Hentikan prosedur pada hasil sesi pertama. Sesi tambahan memerlukan otorisasi baru.
