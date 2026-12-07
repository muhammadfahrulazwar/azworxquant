# Matriks integrasi V6.1

| Komponen | Kecocokan dengan V5/V6 | Keputusan | Bukti |
| --- | --- | --- | --- |
| Nautilus 1.231.0 | Simulasi quote dan akuntansi sudah berjalan di V6 | ADOPT AS DEPENDENCY dalam batas kandidat fixture yang diwarisi | S0/S1 mempertahankan digest Mission 01 |
| Nautilus V2 RC10 | Tidak ada impor `nautilus_trader.backtest.engine` V1 | DEFER | Contoh fanout berjalan pada CPython 3.13. Paritas XAU masih terbuka |
| SMC | FVG upstream dilabeli pada bar tengah, referensi pivot dan struktur bergantung pada masa depan | ADAPT | FVG lokal mengeluarkan event di waktu konfirmasi. Struktur/likuiditas menggunakan definisi sempit |
| SQLite stdlib | Melengkapi order/fill dalam memori | ADOPT AS DEPENDENCY | Arsip atomik dan idempoten |
| Dukungan sumber XAU/USD | Parser fixture memiliki instrumen sintetis eksplisit | DEFER untuk data nyata | Belum ada file dengan hak dan semantik vendor yang terverifikasi |
| DuckDB | Backend riset V5 terbatas | ADOPT AS DEPENDENCY sesuai keputusan historis | Regresi wheel 1.4.4 |
| LEAN, Freqtrade, HftBacktest | Tumpang tindih dengan engine aktif | DEFER atau STANDALONE SERVICE | Rincian per komponen di inventaris |
| Agen/model/UI | Workflow dan dependensi terpisah | REFERENCE ONLY, STANDALONE SERVICE, DEFER atau REJECT sesuai inventaris | Akuisisi/kajian sumber |

[Keputusan per kandidat dan tautan ke file sumber](OPEN_SOURCE_COMPONENT_INVENTORY.md)
