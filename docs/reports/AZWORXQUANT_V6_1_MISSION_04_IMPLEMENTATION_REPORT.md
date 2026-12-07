# AzworxQuant V6.1 — Laporan Implementasi Mission 04

**7 Desember 2026 · Riset historis dan integrasi prediksi**

Implementasi `6857af7310528eb6aee161ffd3bbf5f28217ff7a` melanjutkan Mission 03 dari `eb41e8d0562fdddfd1ea7a31be061dd7c544c2df`. Branch `feature/v6-integration-mvp`. [Commit](https://github.com/muhammadfahrulazwar/azworxquant/commit/6857af7310528eb6aee161ffd3bbf5f28217ff7a) · [Draft PR #2](https://github.com/muhammadfahrulazwar/azworxquant/pull/2)

## Putusan penerimaan

| Area | Status | Bukti |
| --- | --- | --- |
| Workflow backtest dataset vendor | Lulus uji rekayasa sintetis | Validasi impor, replay RC10, tiga strategi, sensitivitas, split kronologis, ledger dan HTML. |
| Prediksi pertama | Lulus integrasi offline | Chronos-Bolt Tiny CPU, 22 inferensi dan 21 outcome, jurnal terpisah, pembanding last-close. |
| Backtest data pasar nyata | Tertahan izin dan dataset | Nol file dan nol tick nyata. Seluruh angka di laporan berasal dari fixture. |
| Keamanan RC10 | Kandidat offline dengan batasan | Attestation wheel terverifikasi pada Mission 03. Audit Cargo.lock menemukan advisory. Dependency closure binary belum terkonfirmasi. |

## Dataset, engine dan ledger

Importer mempertahankan gate hak pemrosesan lokal dan retensi. Runner membaca ulang manifest serta CSV content-addressed di luar repo, mencocokkan checksum, memvalidasi ulang catatan impor, dan mempertahankan label sumber, urutan, timestamp UTC, bid dan ask. File HistData format EST tetap dan CSV UTC didukung. Presisi harga berasal dari dataset. Jumlah, step, biaya, 0/1 tick slippage, latensi, dan batas risiko dapat dikonfigurasi. Kombinasi harga dan kuantitas harus menyelesaikan nilai tepat dalam sen USD. Tidak ada volume pasar yang diasumsikan.

Pada data impor, awal bar yang tidak tercakup dibuang, bar terakhir baru tersedia setelah ada quote konfirmasi, dan gap sumber melebihi batas menggagalkan run. Penutupan candle serta semua sinyal tetap kausal. Run mencatat identitas checksum dataset dan manifest, fingerprint kode V6, konfigurasi, versi engine, skenario, partisi dan strategi. SQLite Mission 03 tetap merekonsiliasi setiap fill, kas dan posisi. S0/S1/S2 tidak dituning ke fixture.

Development menutup data sebelum batas waktu split. Holdout memakai data setelah batas, state strategi baru, dan hanya baseline yang disegel sebelumnya. Ini membatasi penggunaan holdout melalui satu jurnal. Eksperimen lokal dengan database baru tetap memerlukan disiplin operator karena holdout yang sudah dibuka menjadi data yang telah dilihat.

**Tindakan owner untuk validasi nyata:** sediakan satu sesi XAU/USD yang diperoleh secara sah, beserta dokumen izin pemrosesan lokal dan retensi, feed/vendor, spesifikasi presisi dan kuantitas, checksum sumber, zona waktu dan batas sesi. Ikuti langkah impor dan split di [panduan Mission 04](../v6/MISSION_04_RUNBOOK.md).

## Perbandingan strategi

Fixture vendor impor berisi 128 tick. Batas split demonstrasi adalah 5 Januari 2026 14:30 UTC. Development menghasilkan 12 run dari tiga strategi dan empat skenario. Holdout menghasilkan tiga run baseline tanpa trade. Sampel holdout sangat pendek dan hanya membuktikan isolasi partisi.

| Development baseline | Net P&L USD | Komisi USD | Slippage model USD | Drawdown USD | Trade tertutup | Paparan per quote | Penolakan |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| S0 | 0,00 | 0,00 | 0,00 | 0,00 | 0 | 0% | 0 |
| S1 | −0,14 | 0,50 | 0,02 | 0,72 | 1 | 14,17% | 0 |
| S2 | −1,87 | 0,50 | 0,02 | 1,88 | 1 | 13,33% | 0 |

S1 dan S2 masing-masing memiliki satu trade rugi, sehingga win rate 0% dan profit factor 0 pada sampel tersebut. Keduanya tidak terdefinisi untuk S0. Spread dua kali lipat menghasilkan P&L S1 −USD 0,34 dan S2 −USD 1,57 karena jalur stop berubah. Slippage nol menghasilkan −USD 0,12 dan −USD 1,85. Tambahan latensi 100 ms menyebabkan satu `expired_signal` pada masing-masing S1 dan S2 tanpa fill. Hasil tersebut menguji sensitivitas mekanika simulasi pada fixture, dengan daya evaluasi ekonomi yang terbatas.

## Prediksi offline

Kronos pada checkout `67b630e67f6a18c9e9be918d9b4337c960db1e9a` ditinjau hingga model terkecil 4,1 juta parameter. Ukuran parameter bukan blocker utama. Jalur tokenizer OHLCV/amount mencakup fitur yang tidak tersedia dan upstream mengisi nilai yang hilang. Kronos tidak dieksekusi pada feed ini.

Chronos resmi pada checkout `e92ce1f306e69c4a2f734057178dc33b7d11e218` memakai kode berlisensi Apache-2.0. Lisensi bobot diperiksa terpisah melalui model card resmi Apache-2.0. Model Tiny revision `a0e552de83495b5c28c14c71c374f3e33280b340`. Bobot safetensors 34.622.352 byte dengan SHA-256 `75068728d376d2bec670379eeef4bfb4d24c0cfe24d957451f8d19b447030a32` cocok dengan metadata resmi Hugging Face. SHA-256 konfigurasi `278f0086733031635fb1c861cb01c1bad6477420c7fcb19381a2993e335785e0`. [Model dan lisensi bobot](https://huggingface.co/amazon/chronos-bolt-tiny/tree/a0e552de83495b5c28c14c71c374f3e33280b340) · [Kode Chronos](https://github.com/amazon-science/chronos-forecasting/tree/e92ce1f306e69c4a2f734057178dc33b7d11e218)

- Inferensi berjalan di Xeon Platinum 8573C dengan 3 CPU terlihat, limit RAM 8 GiB, 2 thread Torch dan tanpa GPU. Peak RSS proses 447.080 KiB. Median inferensi 7,74 ms dan maksimum 15,34 ms per forecast, di luar pemuatan awal. Versi utama Torch CPU 2.15.0, Transformers 5.26.0 dan Safetensors 0.8.0.
- Input berupa 8 close bid M1 yang sudah tersedia, horizon satu menit. Prediksi pertama diterbitkan pada 14:08 UTC. Jurnal menyimpan versi model/runtime, checksum window, waktu rilis, horizon, prediksi, baseline, latensi dan outcome. Rilis forecast dipersistenkan sebelum outcome ditautkan. Model tidak terhubung ke jalur strategi atau risiko.
- Pada 21 outcome sintetis, MAE Chronos **USD 0,1998** dan last-close **USD 0,2429**. Satu forecast menunggu outcome pada akhir partisi. Perbandingan ini memverifikasi wiring, tanpa dasar untuk menyimpulkan akurasi pasar nyata.
- Audit awal menemukan advisory pada Torch, filelock dan setuptools. Lingkungan diperbarui dan inferensi diulang. Query OSV PyPI terhadap **46 versi** final mengembalikan nol advisory. Pemetaan Torch memakai versi dasar untuk wheel `+cpu`. Temuan ini terbatas pada ekosistem dan versi publik yang diperiksa. [Inventaris AI](../v6/MISSION_04_PREDICTION_DEPENDENCIES.json)

## Audit RC10

Lock upstream tag `v2.0.0rc10`, commit `09d9233f940a52eeba235063367dc3338cd15313`, berisi 920 entri. Seluruh **872 crate registry** diperiksa versi persisnya melalui OSV. Ada **16 advisory pada 15 crate**, termasuk serde_json, libsqlite3-sys dan crypto-bigint serta advisori proyek tidak dipelihara. 48 entri non-registry/workspace diinventaris terpisah. Lock mencakup dependensi opsional dan pengembangan sehingga status di lock tidak membuktikan keberadaan atau jangkauan kode di wheel.

Wheel Linux yang dipakai tetap ber-hash `95a69f10da998add261980d0d9e4555c1c2529561f8b06b9a97eab4ad4273df6`. Attestation PyPI resmi dan pemeriksaan library dinamis tersedia di Mission 03. Build ID ELF `1366024795a0a21b1f8a1cf916ea83208a13b929`. Bagian ELF `.dep-v0` tidak ditemukan, sehingga crate yang terkompilasi dan semua kewajiban lisensi transitif belum dapat dipastikan. Engine upstream berlisensi LGPL-3.0-only. Wheel engine tidak dibundel dalam repositori atau dashboard. Audit SBOM binary, penentuan jangkauan advisory dan review notice distribusi masih diperlukan. [Inventaris RC10](../v6/MISSION_04_RC10_INVENTORY.json) · [Laporan Mission 03](AZWORXQUANT_V6_1_MISSION_03_IMPLEMENTATION_REPORT.md)

## Dashboard dan pengujian

Dashboard statis memperluas Lightweight Charts 5.3.0 dari Mission 03. Pemilih replay, tabel perbandingan, grafik ekuitas dan drawdown, marker struktur dan fill, penolakan, provenance dataset serta engine, dan prediksi tersedia pada satu HTML. Uji Playwright/Chromium offline memverifikasi tiga strategi, 22 baris prediksi dan render chart. Data sintetis diberi label di tampilan.

- Regresi lokal V1/V5 dan V6 di venv V1 mencatat **101 lulus dan 4 skip khusus RC10** dari 105 tes. Suite RC10 Mission 03/04 mencatat **10/10 lulus**. Paritas V1/RC10 tujuh skenario tetap lulus. Seluruh implementasi V5 dipertahankan.
- Tes tambahan mencakup hash dan hak sumber, plan holdout, batas gap, replay deterministik, serta inferensi yang hanya menerima prefix. RC10 tetap untuk penelitian offline dan V1 untuk regresi fixture. [Matriks integrasi](../v6/INTEGRATION_MATRIX.md)

| Workflow pada commit implementasi | Push | Draft PR #2 |
| --- | --- | --- |
| Foundation CI | [Lulus](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47801871135) | [Lulus](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47801886450) |
| V6 isolated engine candidate | [Lulus](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47801871085) | [Lulus](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47801886390) |
