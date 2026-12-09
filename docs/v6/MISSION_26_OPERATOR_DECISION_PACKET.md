# Mission 26 — Keputusan akses data pasar

**Keputusan saat ini adalah tetap memakai fixture.** Kode dan dokumentasi resmi mendukung review berikut, tetapi belum ada bukti persetujuan pengguna yang memenuhi syarat atau lingkungan yang eligible. Klausul 1.4 menyatakan bahwa upaya mengakses dataset dapat dianggap sebagai penerimaan ketentuan, sehingga probe HTTP terhadap host arsip juga ditunda. Dokumentasi ketentuan di GitHub berhasil dibaca. Hal itu tidak menguji konektivitas host dataset. [Ketentuan dataset terpin](https://github.com/binance/binance-public-data/blob/d47bf55acfd83456d6fe57b31f400b42bda83c19/TERMS_AND_CONDITIONS.md) · [Ketentuan Binance](https://www.binance.com/en/about-legal/terms)

| Prasyarat | Bukti yang diperlukan |
| --- | --- |
| Otorisasi dan kelayakan | Operator yang secara sah eligible harus mengonfirmasi persetujuan atas kedua ketentuan, cakupan pribadi nonkomersial, serta negara/lingkungan akses yang eligible. Permintaan misi dan keberadaan URL publik tidak memenuhi syarat ini. |
| Scope internal | ADR 0006 sudah menyetujui audit dependency terbatas untuk environment privat yang dipin. Hanya perlu verifikasi bahwa calon lingkungan masuk dalam scope persetujuan tersebut. Bukti baru diperlukan jika lingkungan, dependency atau ketentuan berbeda. |
| Hak retensi | Ketentuan dataset memberi lisensi CC BY-NC-SA 4.0 bersyarat dan melarang hosting atau eksploitasi tertentu. Retensi hanya untuk scope privat yang disetujui menurut kebijakan repo. Jangan masukkan isi arsip pasar ke GitHub atau artefak publik. |

Field yang dibaca loader adalah `AQ_MODE` (riset simulasi), `AQ_ARCHIVE_PURPOSE` (scope riset privat nonkomersial), `AQ_ARCHIVE_ACCESS_REVIEW` (referensi blob terms terverifikasi) dan `AQ_ARCHIVE_SECURITY_REVIEW` (bukti audit berlaku pada lingkungan itu). Referensi terms yang diverifikasi adalah `d47bf55acfd83456d6fe57b31f400b42bda83c19`. Field tersebut merekam keputusan yang telah diverifikasi. Field tidak membuktikan kelayakan dengan sendirinya. [Gate dan scope](../adr/0005-historical-provider.md) · [Persetujuan terbatas](../adr/0006-limited-dependency-adoption.md)

Tidak ada bukti akses-retensi baru yang lengkap untuk kuotasi XAU/USD Dukascopy atau seri komunitas Coin Metrics dengan kontrak BTC/USDT. Dataset broker, spot, futures, ETF dan token emas tetap memiliki identitas masing-masing. Akuisisi serta pengukuran konektivitas market belum dilakukan. Owner approval untuk replay, usia publikasi native, dan reviewed native admission pin tetap menjadi tiga gate terpisah. [Inventaris](MISSION_25_PROVIDER_INVENTORY.md)
