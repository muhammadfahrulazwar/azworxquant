# Mission 23 — Inventaris sumber dan provenance macro

| Sumber | Status | Kontrak dan batas |
| --- | --- | --- |
| U.S. Bureau of Labor Statistics | Terintegrasi | Public Data API v2 tanpa key, `CUSR0000SA0`, CPI-U All Items U.S. city average, seasonally adjusted, indeks 1982–84=100. CLI mengizinkan satu GET seri dan satu GET kalender CPI per pemanggilan. Tidak ada polling atau retry otomatis. [Kontrak API](https://www.bls.gov/developers/api_signature_v2.htm) · [Katalog seri](https://data.bls.gov/timeseries/CUSR0000SA0) · [Kalender](https://www.bls.gov/schedule/news_release/cpi.htm) |
| BLS archive dan revisi | Ditinjau | Rilis Oktober 2026 mencantumkan embargo 10 November 2026 pukul 08.30 ET. Waktu embargo adalah metadata rilis. Arsip tersebut belum mengikat angka indeks SA presisi penuh yang dikembalikan snapshot API ke vintage awal. BLS dapat merevisi hingga lima tahun indeks SA ketika faktor musiman diperbarui. [Arsip Oktober](https://www.bls.gov/news.release/archives/cpi_11102026.htm) · [Penyesuaian musiman](https://www.bls.gov/cpi/seasonal-adjustment/) |
| BLS hak pakai | Terverifikasi untuk data ini | BLS menyatakan materi yang diterbitkan berada dalam domain publik, dengan pengecualian foto dan ilustrasi yang telah memiliki hak cipta. Atribusi kepada BLS disertakan. Retensi respons data dan jadwal dilakukan di workspace lokal. [Ketentuan BLS](https://www.bls.gov/bls/linksite.htm) |
| FRED dan ALFRED | Ekspor lokal FRED dipertahankan | Jalur ekspor hanya memakai seri allowlist dan retensi yang disetujui. Tanggal vintage ALFRED tidak menetapkan jam ketersediaan. [FRED observasi](https://fred.stlouisfed.org/docs/api/fred/series_observations.html) |
| BEA | Ditunda | UserID dan hak retensi perlu ditinjau per dataset. [API](https://apps.bea.gov/api/) |
| Federal Reserve | Ditunda | Jadwal FOMC dan publikasi H.15 adalah kontrak sumber terpisah. [H.15](https://www.federalreserve.gov/releases/h15/) |
| US Treasury | Ditunda | Fiscal Data memakai kontrak pagination dan identitas seri sendiri. [Fiscal Data](https://fiscaldata.treasury.gov/api-documentation/) |
| New York Federal Reserve | Ditunda | EFFR dan jadwal akuisisi perlu diperiksa terpisah. [EFFR](https://www.newyorkfed.org/markets/reference-rates/effr) |

Ledger capture mempertahankan byte resmi, URL, akuisisi UTC dan SHA-256. Identitas capture mengikat tiga metadata itu. Riwayat menunjukkan vintages yang diamati setelah capture pertama dan mempertahankan versi lama jika nilai berubah. Missing marker tersimpan dalam artefak mentah dan dinormalisasi menjadi nilai kosong. Timestamp yang hanya tersedia sebagai jadwal tetap berlabel jadwal. Ketersediaan deskriptif dimulai pada waktu akuisisi yang terekam. Seluruh baris API ini berstatus tidak eligible untuk evaluasi historis.
