# AzworxQuant Master PRD V6.1

V6.1 melanjutkan [PRD V6.0](AZWORXQUANT_MASTER_PRD_V6.0.md). Operator dapat mengulang simulasi XAU/USD dan memeriksa struktur pasar, hasil fill, status posisi, serta penolakan risiko dari satu file SQLite lokal.

| Persyaratan | Bukti Mission 02 |
| --- | --- |
| Input | Fixture tick bid/ask XAU/USD dengan label sintetis, urutan sumber, UTC dan SHA-256. |
| Runtime | NautilusTrader 1.231.0 CASH long/flat, kebijakan risiko independen, strategi S0/S1 yang diwarisi. |
| Fitur riset | Pivot terkonfirmasi, BOS, CHoCH, sweep dan FVG pada bar bid tertutup M1/M5/M15. Fitur observasional. |
| Bukti persisten | Satu snapshot lengkap per digest. Riwayat memuat struktur, order/fill, hasil kas, posisi flat dan penolakan. |
| Validasi | Prefix invariance, parity replay Mission 01, kill switch dan pembacaan ulang SQLite. |

Data nyata memerlukan hak pemrosesan/retensi yang terverifikasi, spesifikasi instrumen vendor, manifest dan kualitas tick. Laboratorium prediksi/agen, dashboard, order block, dan pasar tambahan memerlukan pengujian terpisah. Eksekusi beruang nyata berada di luar cakupan.
