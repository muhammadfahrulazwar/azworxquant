# Mission 29 — Working Product, increment 1 (2026-12-09)

**Status: Research Preview; belum penerimaan real market / real provider.**

Mission 28 digabung ke `develop` melalui PR #4 (`47818c1`), setelah 35 pemeriksaan CI pada head sebelumnya lulus. Perubahan ini menggunakan mesin Orchestrator yang sudah ada; tidak menambah simulator kedua.

## Hasil yang bisa dilihat langsung

Jalankan Terminal dari branch `feature/v6-working-product`, lalu pilih **Overview → Run complete research preview**. Mode deterministik, dataset sintetis XAU/USD aligned, satu siklus, satu eksperimen, tanpa permintaan AI eksternal. Hasil terakhir dimuat kembali saat reload.

Pengujian lokal menghasilkan satu siklus lengkap, stop `maximum_cycle_count`. Perbandingan tiga fold validasi sintetis base-case:

| Strategi | P&L bersih simulasi (USD) | Drawdown fold terburuk (USD) | Transaksi tertutup |
| --- | ---: | ---: | ---: |
| S0 | 0 | 0 | 0 |
| S1 | -1.41 | 1.74 | 2 |
| S2 | -6.04 | 3.28 | 6 |
| S3 | -9.23 | 5.08 | 8 |

Kandidat tidak memenuhi kriteria eksplorasi base-case. Forecast last-close MAE 0.1500, moving-average 0.3031; artefak Chronos tidak tersedia dalam workspace uji ini. Angka tersebut hanya hasil fixture, bukan bukti keuntungan pasar nyata.

Overview menyediakan grafik equity, daftar fill, win rate, pilihan strategi/fold, observasi ketujuh peran Council (deterministik), perbandingan forecast, sejarah sesi, dan status market capture. API memverifikasi trace, receipt, batch dan memory sesuai mekanisme yang sudah ada sebelum menampilkan fold validasi base-case yang dievaluasi. Data holdout tidak ditampilkan. Tidak ada data nyata atau rahasia yang dipublikasikan.

## Verifikasi

- Regresi lengkap Linux Python 3.12 dengan browser wajib: 357 tes, 341 lulus, 16 skip, nol gagal/error (139,944 detik).
- Dua tes baru lulus: API/sealed batch readback dan browser (satu klik, chart, fill, forecast, Council, penghitung job, persistensi setelah reload, viewport desktop/mobile, tanpa JavaScript error).
- Playwright menggunakan Chromium 158.0.1 dari paket npm `@sparticuz/chromium` yang hanya dipasang di lingkungan tes sementara. Unduhan browser Playwright diblokir, dan Chromium sistem tidak lengkap. Tidak ada perubahan dependensi runtime atau CI untuk workaround ini.
- Aset chart diverifikasi menggunakan hash yang telah dipin repository.

## Penerimaan yang masih terbuka

- Data Binance Vision/Historical XAU/USD memerlukan konfirmasi hak dan sumber dari pemilik serta bukti admission; tidak ada data nyata yang diambil tanpa izin tersebut. Dashboard mengakui kondisi kosong.
- Council nyata tetap melalui gateway yang dipilih operator; tidak ada inferensi atau biaya pada increment ini. OpenRouter/9Router lokal tidak terhubung ke lingkungan ini.
- Native RC10 publication-age check dan rilis CPI tetap mengikuti batas waktu yang telah didokumentasikan. Paper forward untuk feed nyata dan evaluasi out-of-sample belum dilakukan.
- Tidak ada perdagangan real, deployment, perubahan risk limit atau pelonggaran gate. Windows/Edge hosted diverifikasi melalui CI branch ini, bukan diklaim dari pengujian Chromium lokal.

## Perbaikan CI browser (9 Desember 2026)

Pada head `fce2522`, 34 dari 35 job hosted lulus. [Windows Python 3.12/Edge](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48274137842/job/148199337481) gagal di `test_provider_settings_edge_ui`: selector teks mencocokkan link Provider Settings serta tombol AI provider settings. Tes Mission 29 sendiri lulus. Selector diperbaiki menjadi role link dengan nama tepat, dan tes Overview memeriksa kedua jalur. Dua tes Mission 29 serta skenario provider mock yang dijalankan dengan Chromium di Linux lulus lokal (tiga tes, nol gagal). Tidak ada perubahan aplikasi atau pengurangan assertion; CI Edge ulang masih diperlukan.
