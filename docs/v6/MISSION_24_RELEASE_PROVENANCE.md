# Mission 24 — Provenance rilis dan vintage CPI

| Bukti BLS | Hasil verifikasi |
| --- | --- |
| CPI Oktober 2026, arsip USDL-26-1685 | Embargo tercatat 10 November 2026 pukul 08.30 ET atau 13.30 UTC. Tabel CPI memuat indeks yang tidak disesuaikan serta perubahan persentase yang disesuaikan. Nilai SA 337,476 dari API tidak ditemukan sebagai nilai level vintage awal yang dapat dipasangkan langsung. [Arsip rilis](https://www.bls.gov/news.release/archives/cpi_11102026.htm) |
| Workbook revisi indeks 2021–2025 | Sheet `U_S__CITY_AVG` memuat `CUSR0000SA0` dengan tipe `SEASONALLY ADJUSTED INDEX`. Baris 2024 dan 2025 menghasilkan 23 angka yang sama persis dengan API setelah decoding representasi float Excel ke presisi BLS tiga desimal. Oktober 2025 kosong dan tetap kosong. [Workbook resmi](https://www.bls.gov/cpi/tables/seasonal-adjustment/revised-seasonally-adjusted-indexes-2025.xlsx) |
| Metode dan tanggal vintage | BLS mendokumentasikan bahwa hasil perhitungan ulang 2021–2025 tersedia pada 13 Februari 2026. Halaman ini memberi tanggal, sehingga timestamp publikasi tingkat nilai tetap kosong. [Metode BLS](https://www.bls.gov/cpi/seasonal-adjustment/) |
| Hak dan retensi | Data BLS yang ditinjau berada dalam domain publik dengan atribusi. Workbook dipertahankan sebagai byte asli di SQLite, dengan waktu akuisisi yang dicatat setelah pembacaan HTTP. [BLS](https://www.bls.gov/bls/linksite.htm) |

SHA-256 workbook `363cfdd983caf798bdf738f7b08fd6a00411d4f696e36563fe6687e79c29d34a`. Waktu paling awal untuk verifikasi gabungan adalah maksimum waktu akuisisi API dan workbook. Angka yang cocok membuktikan vintage revisi tahunan. Tidak ada bukti ketersediaan level asli dalam menit rilis. Karena itu nol observasi dianggap eligible untuk analisis historis.

Event penelitian berasal dari rilis sintetis DGS2 yang dipin pada fixture aligned. Rilis diketahui mulai timestamp akuisisi sintetis. Angka CPI publik dan quote sintetis diproyeksikan pada bagian terpisah di Terminal. Tidak ada feed konsensus independen yang diintegrasikan. Nilai bulan sebelumnya tidak digunakan sebagai konsensus.
