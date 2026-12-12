# Laporan implementasi dan verifikasi AzworxQuant V6.1

**10 Desember 2026, WIB** · Pratinjau riset lokal · [Draft PR #10](https://github.com/muhammadfahrulazwar/azworxquant/pull/10)

## Integrasi

Implementasi Application dari Kiro diteruskan pada `codex/application-completion`. Commit implementasi `22e8eb9d01518db9a7a0271e0f268d8aabdcf964` memakai basis Trading `028611264d8316b487b3cb6118f987aad9dcaa62`, yang sudah memuat Intelligence. Spesifikasi, hasil pengujian historis, dan implementasi Kiro dipertahankan. [PR #8](https://github.com/muhammadfahrulazwar/azworxquant/pull/8) · [PR #9](https://github.com/muhammadfahrulazwar/azworxquant/pull/9)

- Observasi Council yang berisi ringkasan tampil dengan label **View observation** di Overview dan Intelligence Hub. Kesalahan tanpa ringkasan tetap dapat dibuka melalui **View error**.
- **Market candles** menampilkan fixture sintetis XAU/USD atau data baca-saja BTC/USDT. **Paper fills** menampilkan OHLC dan penanda BUY/SELL dari transaksi simulasi pada instrumen yang dipilih. Penanda menggunakan harga fill setelah slippage dan bucket UTC dari waktu eksekusi yang disimpan bersama transaksi. Beberapa fill dalam satu bucket dapat bertumpuk secara visual. Harga individual tetap tersedia di riwayat order.
- Migrasi SQLite menambahkan `filled_utc`. Order lama tetap ada di jurnal. Plot hanya mencakup fill yang memiliki waktu eksekusi tercatat. Uji migrasi lokal mengonfirmasi bahwa fill lama tetap identik setelah skema dinaikkan.
- Commit `47b420a81b5aed809ca5c7b80d7298b7bb63356f` menegaskan sumber grafik lewat pilihan seri dan badge provenance. Commit tersebut juga memperbaiki fixture mock HTTP Mission 11 agar membaca seluruh request dan menyertakan panjang respons. Satu job Windows sebelumnya menerima kesalahan koneksi loopback sebelum mencapai asersi. Keempat uji Mission 11 lulus setelah perubahan. [Job awal Windows](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48490598853/job/148960262104)

## Verifikasi lokal

- Windows, CPython 3.13.17, Microsoft Edge 158.0.4370.61 melalui Playwright 1.65.3. Workstation berjalan pada loopback dengan workspace sementara. Siklus Overview, Council deterministik, Strategy Research Lab, backtest referensi, persetujuan paper, runner sintetis, dan riwayat portofolio dijalankan melalui antarmuka dan API yang sudah ada. Sesi Edge dengan jendela terbuka merender kedua seri pasar dan menunjukkan status kosong untuk paper BTC/USDT.
- Sebanyak 16 tangkapan Edge berasal dari delapan halaman pada lebar 1280 dan 390 piksel. Pemeriksaan visual mencakup label Council, harga dan penanda paper, tampilan responsif, serta status konektor. Tangkapan yang dipublikasikan memakai lingkungan lock CI agar hanya memuat data sintetis dan paper. [Indeks tangkapan layar](screenshots/final/README.md)
- SHA-256 gambar utama `trading-workstation-desktop.png` adalah `b655cd682c07875e6158387c2e6ff256778ba8f0ba50c7ec3fc2f189728b1f35`. SHA-256 `intelligence-hub-desktop.png` adalah `866f573599aa4d89b0571826f85ee7d426fc60e0e37053dae1fee20e79fdf1f4`.
- CCXT 4.5.97 dipulihkan dari `requirements-v6-ccxt.lock.txt` menggunakan wheel dan verifikasi hash. `uv pip check` lulus. Terminal mengembalikan HTTP 200 untuk tiga candle XAU/USD sintetis dan tiga candle BTC/USDT Binance baca-saja. Lingkungan verifikasi lock CI terpisah karena lock terminal dan CCXT mematok versi `idna` berbeda.

## Privasi dan keamanan

Pemeriksaan `tools.check_release_privacy` atas file staged dan tracked menghasilkan nol temuan. Tujuh uji keamanan dan integrasi lulus, termasuk penyimpanan rahasia, pembatasan risiko, dan emergency stop. OSV melaporkan nol advisory untuk 27 pin aplikasi CI serta 36 pin lock CCXT pada saat pemeriksaan. Bukti yang dipublikasikan berasal dari fixture dan ledger simulasi sementara.

## Regresi dan CI

Regresi dijalankan dengan `python -m tools.run_ci_tests` pada lingkungan wheel hash-pinned yang sama dengan lane browser CI. Pengaturan lokal mencakup `AQ_MODE=paper`, `AQ_REQUIRE_TERMINAL=1`, `AQ_REQUIRE_ANALYTICS=1`, `AQ_REQUIRE_INTELLIGENCE=1`, `AQ_REQUIRE_CANDIDATES=1`, `AQ_REQUIRE_BROWSER=1`, `POLARS_MAX_THREADS=2`, dan `AQ_PLAYWRIGHT_CHANNEL=msedge`. Variabel `AQ_LIGHTWEIGHT_BUNDLE` dan `AQ_LIGHTWEIGHT_LICENSE` menunjuk ke aset yang dipin CI.

- Hasil lokal pada lock CI adalah **478 uji, 464 lulus, 14 skip, 0 gagal, 0 error**, dalam 780,030 detik. Skip mencakup engine native terisolasi, kemampuan symlink Windows, serta artefak Chronos dan workbook resmi yang absen. Uji browser Trading dengan CCXT terpasang lulus pada pengulangan terfokus.
- Dua masalah harness browser teridentifikasi di CI awal. Intersepsi checkpoint sekarang melewatkan polling berikutnya setelah satu konflik yang disimulasikan. Asersi ukuran target 44 px mengakomodasi selisih subpiksel 0,0001 px dari Chromium. Uji terfokus untuk keduanya lulus di Edge. [Log Windows](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48490631817/job/148960365018) · [Log Linux](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48490598853/job/148960262114)
- Uji Intelligence kini menunggu panel forecast selesai memuat. Uji Market Data menunggu konfirmasi HTTP 200 untuk penangkapan fixture sebelum memeriksa canvas. Uji terfokus keduanya lulus. [Log Intelligence](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48491306637/job/148962597643) · [Log Market Data](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48491306637/job/148962597420)
- Batch eksplorasi pada lingkungan tambahan CCXT sempat gagal pada tiga uji. Asersi grafik yang dimuat sebelum perbaikan label lulus pada rerun, uji Orchestrator lulus setelah perbaikan intersepsi, dan uji Overview lulus lima kali ketika diagnostik worker diaktifkan. Run lengkap yang menjadi acuan adalah lingkungan lock CI.
- Foundation CI mencakup Python 3.12 dan 3.13 pada Windows dan Linux, Edge dan Chromium, parity sintetis, serta pemeriksaan dependensi. Hasil untuk commit terkini tersedia di [Checks PR #10](https://github.com/muhammadfahrulazwar/azworxquant/pull/10/checks).

Jalankan ulang tangkapan lokal dengan `python -m tools.capture_application_screenshots --channel msedge` pada lingkungan yang sama dan arahkan `--output` ke direktori bukti baru.

## Penerimaan eksternal

- Dataset historis berizin, validasi ekonomi, dan forward paper dengan sumber eksternal memerlukan bukti hak penggunaan, provenance, serta persetujuan admission yang sesuai. Pemeriksaan Binance di atas hanya membuktikan jalur baca-saja.
- Penerimaan provider AI eksternal, konektor MT5 demo, dan artefak native yang memerlukan lingkungan khusus berada di luar bukti lokal ini. Verifikasi berlangsung pada mode paper dan AI offline.
- Status rilis adalah pratinjau riset. Draft PR berada pada basis Trading dan menunggu keputusan pemilik untuk promosi.
