# Mission 25 — Sumber market data dan hak retensi

| Kandidat | Semantik dan bukti | Keputusan |
| --- | --- | --- |
| Binance Vision BTC/USDT spot | Arsip bulanan OHLCV 1h, volume BTC, checksum resmi, UTC. Dokumentasi menjelaskan perubahan unit spot menjadi mikrodetik mulai 2025-01-01. Dua GET per koleksi, tanpa kredensial, tanpa retry pada penolakan. | Adapter repo dipakai ulang. Percobaan Cloud berhenti sebelum HTTP pada persyaratan purpose. Review kelayakan dan ketentuan operator tetap terpisah sesuai Phase 02. Tidak ada data venue asli yang diunduh. [Dokumentasi](https://github.com/binance/binance-public-data) · [Kebijakan repo](../licenses/phase02.md) |
| Dukascopy XAU/USD dan EUR/USD | Halaman historical feed diperiksa. Kuotasi broker OTC dan kontrak feed harus dilabeli sesuai sumber. Bid/ask tidak membuktikan harga acuan spot universal. | Ditunda. Retensi, persyaratan penggunaan, akses dan batas request untuk pengambilan melalui aplikasi belum terbukti. [Halaman historis](https://www.dukascopy.com/swiss/english/marketwatch/historical/) |
| Coin Metrics | Dokumentasi API v4 ditemukan. Cakupan paket komunitas, izin retensi untuk seri pasar spesifik, dan cadence perlu diverifikasi. | Ditunda. Tidak ada akuisisi pasar melalui kandidat ini. [Dokumentasi](https://docs.coinmetrics.io/api/v4) |
| SOL/USDT spot | Pasar spot berbeda yang membutuhkan kontrak instrumen dan scope sendiri. | Ditunda. Implementasi hanya memakai BTC/USDT 1h. |

Emas futures, ETF, harga indikatif dan token emas memiliki semantik berbeda dari XAU/USD. Aplikasi tidak menggunakan substitusi tersebut. Label terbaru pada Terminal berarti candle terakhir dalam capture dan tidak menyatakan harga tick terbaru. Venue, jenis data, timestamp UTC, nilai OHLCV desimal, checksum mentah, dan identitas receipt dapat diverifikasi pada readback. Bid, ask dan spread tetap kosong karena arsip tidak menyediakannya.

Retensi fixture bersifat lokal dan terpisah dari jalur data publik. Penyimpanan pengguna tetap private. Alur capture tidak mengubah review hak data dan tidak memberi izin replay. SQLite menjadi indeks riset yang diverifikasi terhadap raw receipt. Manifest serta Parquet untuk pipeline Phase 02 tidak diubah. Seluruh keluaran Mission 25 yang menyertakan candle menggunakan fixture sintetis.
