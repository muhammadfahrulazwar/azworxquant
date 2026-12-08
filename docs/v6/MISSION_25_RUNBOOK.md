# Mission 25 — Runbook capture market dan CPI

## Market Data

Jalankan Terminal loopback dari workspace di luar checkout dengan aset chart yang sudah dipin. Buka **Market Data**, pilih bulan fixture, dan klik **Capture synthetic month**. **Refresh captures** membaca ulang ledger dan raw receipt. Menu **Binance Vision BTC/USDT spot archive** menampilkan ketersediaan capture publik secara terpisah. Bulan berikutnya dapat ditambahkan tanpa menggandakan bulan yang sudah diverifikasi.

```sh
python -m tools.run_mission25_market --workspace /tmp/aq25-terminal --month 2025-02 --fixture
```

Akuisisi eksternal tetap melalui adapter Phase 02 yang telah ada dan mengikuti review akses yang ditetapkan repositori. Tidak ada akuisisi jaringan market dari halaman Terminal. Tampilan memuat candle yang sudah ditutup dan volume dasar jika tersedia. Feed tidak menyediakan spread atau streaming.

## Baseline CPI dan polling prospektif

Baseline diambil sebelum rilis. Jadwal resmi untuk referensi November 2026 adalah **10 Desember 2026 pukul 13.30 UTC atau 20.30 WIB**. Gunakan direktori yang sama untuk baseline dan semua percobaan sesudah jadwal. Tinjau status jadwal bila BLS mengubahnya. [Jadwal resmi BLS](https://www.bls.gov/schedule/news_release/cpi.htm)

Linux, jalankan dari root checkout dengan CPython 3.12 atau 3.13.

```sh
python3 -m tools.run_mission23_macro acquire --workspace /tmp/aq25-cpi
# Run at or after 20:30 WIB, inside the 30-minute window
python3 -m tools.run_mission25_cpi --workspace /tmp/aq25-cpi --period 2026-11-01
```

Windows PowerShell, jalankan dari root checkout. Python memerlukan IANA tzdata untuk zona `America/New_York`.

```powershell
py -3.13 -m tools.run_mission23_macro acquire --workspace "$env:LOCALAPPDATA\AzworxQuant\aq25-cpi"
# Run at or after 20:30 WIB, inside the 30-minute window
py -3.13 -m tools.run_mission25_cpi --workspace "$env:LOCALAPPDATA\AzworxQuant\aq25-cpi" --period 2026-11-01
```

Perintah polling melakukan satu request per invocation ketika jendela terbuka. Ledger menyimpan maksimal delapan reservasi per periode, dengan jeda minimal satu menit. HTTP 429 atau batas resmi yang dilaporkan API menghentikan invocation berikutnya untuk periode tersebut. Sebelum rilis, setelah akhir jendela, atau sesudah hasil pertama ditemukan, tidak ada request baru. Hasil yang belum muncul dapat diperiksa kembali setelah satu menit selama pagu dan jendela masih terbuka. Simpan workspace lengkap untuk menjaga waktu pertama teramati setelah restart.

Observasi API mengetahui nilai seri saat pemeriksaan lokal. Publikasi level persis dan kelayakan backtest tetap memerlukan bukti tambahan. Capture reguler sesudah rilis dapat mencatat revisi di ledger existing tanpa mengganti capture yang lebih awal. Verifikasi browser menggunakan variabel pada [Runbook Mission 24](MISSION_24_RUNBOOK.md) dan `AQ_M25_SCREENSHOTS` bila perlu menyimpan tangkapan.
