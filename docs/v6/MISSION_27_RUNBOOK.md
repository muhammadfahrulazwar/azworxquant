# Mission 27 — Prosedur verifikasi

## Cloud dengan provider sintetis

Siapkan dependensi yang dipin, Chromium Playwright dan aset grafik terverifikasi menurut [Mission 20](MISSION_20_RUNBOOK.md). Dari root repositori, jalankan `python -m unittest discover -s tests -v` dengan `AQ_REQUIRE_TERMINAL=1`, `AQ_REQUIRE_ANALYTICS=1`, `AQ_REQUIRE_INTELLIGENCE=1`, `AQ_REQUIRE_CANDIDATES=1` dan `AQ_REQUIRE_BROWSER=1`. Jalur fixture regresi historis tersedia di [Mission 26](MISSION_26_RUNBOOK.md). Gunakan `AQ_M27_EVIDENCE` dan `AQ_M27_SCREENSHOTS` untuk menyimpan keluaran Mission 27 di luar checkout. Untuk menjalankan enam tes Mission 27 saja, gunakan `python -m unittest discover -s tests -p "test_v6_mission27.py" -v`. Transport sintetis aktif melalui injeksi tes dan tidak membutuhkan jaringan provider.

## Windows dan 9Router setelah otorisasi terpisah

1. Dari root checkout revisi Mission 27, jalankan `.\tools\launch_terminal.ps1` di PowerShell. Buka URL loopback dengan token bootstrap yang dicetak launcher. Jaga token dan API key tetap privat.
2. Di **AI Gateway**, masukkan base URL 9Router lokal yang sudah terpasang, misalnya `http://127.0.0.1:20128/v1`, dan API key sesi. Di Advanced Settings, pilih override `azworxquant` dan masukkan ID respons upstream yang telah disetujui untuk combo itu. Gunakan headroom 1.024 dan batas biaya nol untuk penerimaan ini.
3. Jalankan **Test Connection** dan periksa combo muncul di katalog. Klik **Save & Connect**. Catat discovery sebagai pemeriksaan awal.
4. Di **Research Orchestrator**, pilih **Aligned market, macro and forecasts** dan **Authorized external AI**. Jalankan satu siklus dengan satu eksperimen, tujuh permintaan, 16.384 token, batas biaya nol, dan waktu sesi 120 detik setelah otorisasi mencakup route serta fallback internalnya. Pilih hanya data sintetis.
5. Periksa tujuh peran, status validasi proposal, eksperimen dan refleksi, lalu buka kembali sesi dari **Research session history**. Catat route, model yang dikembalikan, token estimasi/reservasi/pelaporan/pembebanan, ketersediaan biaya, latensi, dan stop reason. Untuk audit, cocokkan dengan log penggunaan 9Router dan simpan hanya ringkasan tanpa kredensial.
6. Bila terjadi error autentikasi, batas laju, timeout, schema, identitas model, biaya, atau overage, simpan status dan hentikan penerimaan. Rekonsiliasi status provider sebelum mencoba sesi baru. Seluruh tahap, termasuk keberhasilan eksperimen, harus terlihat untuk menyatakan Windows dan route tersebut diterima.
