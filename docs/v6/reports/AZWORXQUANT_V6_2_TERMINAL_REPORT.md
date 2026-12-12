# Laporan implementasi AzworxQuant V6.2

Redesain dibangun di atas `9256b89` pada `codex/application-completion` untuk [draft PR #10](https://github.com/muhammadfahrulazwar/azworxquant/pull/10).

- **Trading** menjadi halaman awal. Grafik interaktif, watchlist, saldo, ekuitas, PnL, tiket order, dan kontrol bot tersedia dalam satu layar desktop. Posisi, order, dan transaksi memiliki tab tersendiri. Panel keputusan menampilkan alasan dan confidence yang tersedia dari runner.
- **Intelligence** menampilkan kesimpulan Council dan keputusan terbaru sebelum bukti dan diagnostik. Analisis makro, kalender, forecasting, riset, strategi, backtesting, dan riwayat eksperimen dapat dibuka dari navigasi kontekstual.
- **Portfolio** menampilkan saldo, PnL, grafik ekuitas dan drawdown, posisi terbuka, riwayat transaksi, dan metrik risiko.
- **Settings** memusatkan gateway AI, konektor broker dan bursa, MT5 demo, pemantauan Solana, preferensi bot, batas risiko, dan diagnostik. Sidebar desktop dapat diciutkan. Navigasi seluler mendukung fokus keyboard dan Escape.

Akun tetap dalam mode paper. Data sintetis dan seri yang tidak tersedia ditandai pada sumbernya. Emergency Stop memakai kontrol dan konfirmasi yang sama. Kontrak API, penyimpanan, batas risiko, gerbang penerimaan, dan otorisasi pengeluaran tetap berlaku.

## Verifikasi

Tangkap ulang empat halaman dengan Chromium menggunakan bundel grafik terverifikasi. Alat tangkap menjalankan aplikasi lokal, membuat hasil riset sintetis dan order paper, lalu memeriksa lebar layar dan keterlihatan grafik, tiket, serta kontrol bot pada desktop.

```sh
python -m tools.capture_application_screenshots --channel chromium --output /path/to/screenshots
AQ_REQUIRE_TERMINAL=1 AQ_REQUIRE_ANALYTICS=1 AQ_REQUIRE_INTELLIGENCE=1 \
AQ_REQUIRE_CANDIDATES=1 AQ_REQUIRE_BROWSER=1 python -m unittest discover -s tests -v
```

Viewport tangkapan mencakup 1920×1080, 1366×768, dan 390×844. Untuk regresi lokal Windows, jalankan suite yang sama di PowerShell dengan `AQ_PLAYWRIGHT_CHANNEL=msedge` dan jalur aset grafik terverifikasi sesuai [runbook Mission 27](../MISSION_27_RUNBOOK.md). Periksa skenario pengaturan provider di Edge, launcher PowerShell, dan penanganan path Windows. Penerimaan MT5 demo dengan akun operator memerlukan lingkungan Windows dan kredensial demo yang sudah disetujui.
