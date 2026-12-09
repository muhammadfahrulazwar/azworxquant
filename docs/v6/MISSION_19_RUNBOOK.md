# Mission 19 — Runbook Macro Intelligence

## Demo offline

Jalankan dari checkout dengan CPython 3.12 atau 3.13. Demo dan benchmark hanya memakai pustaka standar.

```sh
python -m tools.run_mission19_macro demo
python -m tools.run_mission19_macro demo --as-of 2025-05-13T12:40:00Z
python -m tools.run_mission19_macro demo --as-of 2025-06-12T12:31:00Z
python -m tools.run_mission19_macro benchmark
```

CPI April di snapshot sebelum 12:45 UTC pada 13 Mei 2025 masih terjadwal dengan penundaan. Nilai sintetis 319,3 tersedia mulai 12:45 UTC. Revisi 319,8 muncul pada 12 Juni dan nilai sebelumnya tetap tercatat. Referensi periode dan vintage terpisah. Saat data datang sesudah publikasi, akuisisi menjadi batas pertama penggunaan. Zona browser hanya mengubah tampilan. Gunakan ISO 8601 dengan offset pada kontrol waktu.

## Terminal dan browser

Gunakan venv dan aset grafik terverifikasi dari [runbook terminal](MISSION_18_RUNBOOK.md). Profil makro opsional memberikan status dari `configs/macro_providers.example.json`. Launch dengan `--macro-config` dan pilih **Macro Intelligence**. Endpoint sesi dan autentikasi sama dengan terminal yang sudah ada.

```sh
python -m azworxquant.v6.terminal --workspace /tmp/aq19-terminal --no-browser \
  --bundle /path/to/bundle.js --license /path/to/LICENSE \
  --macro-config configs/macro_providers.example.json
```

API baca `/api/v1/macro/capabilities`, `/api/v1/macro/indicators`, dan `/api/v1/macro/summary?as_of=2025-05-16T14:00:00Z`. Summary memuat kalender, histori semua vintage yang sudah diketahui, observasi terbaru, fitur dan preview MacroAnalyst. Preview mock Terminal adalah respons skrip. Tes Gateway yang terpisah memakai transport mock melalui origin dan anggaran Gateway. Job **Offline council** memakai cutoff bar development terakhir dari ledger XAU/USD dan dapat menampilkan observasi yang lebih lama dibanding snapshot demo.

```sh
python -m pip install --only-binary=:all: --no-deps --require-hashes \
  -r requirements-v6-terminal.txt -r requirements-v6-browser.txt \
  -r requirements-v6-analytics.txt -r requirements-v6-intelligence.txt \
  -r requirements-phase02-candidate.txt
python -m pip check
python -m playwright install chromium
AQ_REQUIRE_TERMINAL=1 AQ_REQUIRE_ANALYTICS=1 AQ_REQUIRE_INTELLIGENCE=1 AQ_REQUIRE_BROWSER=1 \
  AQ_REQUIRE_CANDIDATES=1 AQ_LIGHTWEIGHT_BUNDLE=/path/to/bundle.js AQ_LIGHTWEIGHT_LICENSE=/path/to/LICENSE \
  AQ_MACRO_SCREENSHOTS=/tmp/aq19-screenshots python -m unittest discover -s tests -v
```

Wheel browser yang dipilih pip untuk CPython 3.12 Cloud tidak cocok dengan hash greenlet yang ada. Verifikasi mandatory menggunakan 3.13 dan pin yang sudah ada. Jangan mengganti hash untuk mengatasi pemilihan wheel.

## Ekspor lokal FRED

Sebelum import, operator perlu memastikan hak akses, retensi per seri dan sumber respons. Simpan ekspor JSON observasi tunggal dan catat ID seri, waktu akuisisi sebenarnya dan digest sumber. Konfigurasi contoh mempunyai retensi `false`. Setelah persetujuan lokal dicatat, tetapkan `retain` ke `true` pada salinan profil. ID seri harus sesuai dengan ekspor. Perintah membaca file lokal dan mengeluarkan hitungan saja. Profile contoh mencatat referensi environment server tanpa mengakses nilainya.

```sh
python -m tools.run_mission19_macro import-fred --config /path/to/approved-macro-profiles.json \
  --profile fred-local --indicator CPIAUCSL --acquired '2025-05-16T14:00:00Z' \
  --export /path/to/permitted-cpiau.json --workspace /path/to/local-macro-research
```

Waktu di atas adalah contoh format. Pakai waktu akuisisi aktual. DB import terpisah dari DB fixture Terminal. Tanggal realtime FRED disimpan sebagai label vintage tanpa inferensi waktu publikasi. Batas ekspor adalah 256 KiB dan 1.000 observasi. Akuisisi live memerlukan otorisasi tersendiri, hak retensi terverifikasi dan anggaran request eksplisit sebelum smoke test yang terpisah. Profil Mission 19 hanya menerima kuota nol. [Inventaris](MISSION_19_DATA_SOURCE_INVENTORY.md)
