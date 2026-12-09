# Laporan Implementasi AZWORXQUANT V6.1 Mission 22

## Hasil

Research Orchestrator mendukung fixture selaras `strategy-lab-aligned-v2`. Resep market yang sudah terverifikasi tetap utuh dan diikat ke jadwal macro sintetis baru dengan hash tetap. Envelope V2 mengikat fingerprint dataset dan konfigurasi, identitas sesi, instrumen, timeframe, partisi, waktu observasi dan ketersediaan, cutoff, serta hash artefak dan payload. SQLite tetap menyimpan checkpoint dan hasil. Kolom validasi pada Strategy Lab adalah fold sintetis yang sudah berulang kali dieksplorasi. Hasilnya tidak dipakai untuk memilih parameter pada sesi berikutnya.

MacroAnalyst menerima nilai release yang sudah diketahui pada cutoff. DGS2 awal 3,71 baru tersedia setelah akuisisi 14.09 UTC. Revisi 3,72 baru tersedia pada 14.35 UTC. Revisi yang dipublikasikan sebelum cutoff tetapi baru diakuisisi pukul 16.00 UTC, serta CPI yang baru terbit esok hari, tetap di luar konteks. DFII10 terdeteksi stale. Uji juga menolak record macro dan forecast yang diresegel dengan timestamp masa depan.

## Forecast CPU yang dijalankan

Artefak Chronos dibuat offline dari sumber `e92ce1f306e69c4a2f734057178dc33b7d11e218`, model `amazon/chronos-bolt-tiny` revisi `a0e552de83495b5c28c14c71c374f3e33280b340`, dan bobot SHA-256 `75068728d376d2bec670379eeef4bfb4d24c0cfe24d957451f8d19b447030a32`. Runtime terpasang sesuai lock dengan PyTorch 2.15.0+cpu, Transformers 5.26.0 dan Safetensors 0.8.0. Proses yang terpisah kompatibel dengan batas RAM worker Terminal karena Terminal memuat artefak, bukan model.

| Kandidat | Origin bersama | MAE USD |
| --- | ---: | ---: |
| Last close | 57 | 0,1500 |
| Moving average | 57 | 0,3031 |
| Chronos-Bolt Tiny p50 | 57 | 0,1261 |

Chronos menghasilkan RMSE 0,1457 USD, akurasi arah 57,9%, dan coverage interval p10–p90 100% dengan lebar rata-rata 0,8887 USD. Sampel 57 origin yang cocok berasal dari satu sesi sintetis. Coverage ini hanya ukur terhadap sampel tersebut. Model berjalan sekitar 0,683 detik untuk inferensi, 14,952 detik untuk cold start dan mencapai peak RSS sekitar 484,9 MiB. PredictionAnalyst memakai ringkasan hasil yang telah selesai pada cutoff.

## Demonstrasi dan batas

| Skenario | Hasil |
| --- | --- |
| A–B. Sesi selaras dan forecast nyata | Satu siklus deterministik lengkap dengan macro, dua baseline statistik, dan hasil CPU Chronos. |
| C–D. Council dan pilihan kandidat | Tujuh peran memakai dua profil Gateway, alias terverifikasi dan transport mock. Dua respons sah memilih lookback 3 dan 5. Keduanya menjalankan batch yang sah. Jalur HTTP loopback riil juga diuji terpisah. |
| E. Memori lintas sesi | Sesi A mencatat eksperimen lookback 3. Sesi B memilih kembali episode dari A dan mengecualikan kombinasi tersebut, sehingga menjalankan lookback 5. Bukti yang dialihkan hanya trial development dari sesi market yang sama. |
| F–G. Penolakan bukti | Memori yang rusak atau grid yang tidak cocok menghentikan sesi sebelum replay. Macro dan forecast yang tersedia setelah cutoff ditolak walau hash payload dihitung ulang. |
| H–I. Proposal dan request | Parameter di luar grid ditolak. Batas dua request berhenti tepat pada dua percobaan. |
| J. Pembatalan dan resume | Pembatalan setelah macro berhenti tanpa eksperimen. Injeksi putus setelah batch tersegel dan sebelum checkpoint memakai cache pada resume. |
| K. Bukti wajib hilang | Meminta Chronos tanpa artefak menghasilkan `required_evidence_unavailable`. |

Dalam perbandingan fold sintetis, base net PnL S3 untuk lookback 3 dan 5 adalah −9,23 dan −6,81 USD. Keduanya gagal memenuhi kriteria eksploratori. Museum of Failures menyimpan episode tersebut. Penggunaan memori mengurangi pengulangan kandidat yang telah diuji. Perbedaan nilai di atas tidak menyatakan kenaikan performa strategi.

## Verifikasi dan performa Cloud

Baseline Mission 21 pada `7f8dfa3ec68ab6cdd6320017d405c3292bd15590` menghasilkan 274 lulus, 11 skip, nol gagal dan nol error dari 285 tes. Suite akhir menghasilkan 285 lulus, 11 skip, nol gagal dan nol error dari 296 tes. Lima skip memerlukan kandidat NautilusTrader, lima memerlukan lingkungan RC10 terisolasi, dan satu memerlukan engine opsional. Playwright Chromium memakai FastAPI loopback asli untuk membuka sesi deterministik dan sesi mock yang memakai memori sesi pertama. Bukti desktop dan mobile merekam alur terintegrasi. Uji Gateway juga memeriksa reservasi, konkurensi dan fallback melalui suite yang sudah ada.

Pada satu pengukuran berpasangan, satu siklus fixture Mission 21 memerlukan 2,354 detik dengan SQLite 659.456 byte dan peak RSS 32,62 MiB. Satu siklus bukti selaras memerlukan 2,055 detik dengan SQLite 675.840 byte dan peak RSS 32,88 MiB. Tahap Council deterministik masing-masing memerlukan 41,3 dan 38,0 ms. Perbandingan satu sampel ini tidak mengestimasi percepatan. Median waktu startup pada tujuh percobaan berselang-seling adalah 0,679 detik pada baseline dan 0,669 detik pada build Mission 22. Terminal tidak menambah dependensi. Lingkungan Chronos CPU terpisah memakai 46 distribusi yang dipin dengan 1.073.596.972 byte di `site-packages`. Angka ini berasal dari Cloud Linux CPython 3.13.5. Windows Edge tetap belum diverifikasi untuk revisi ini.

## Operasi dan status admisi

Terminal memakai profil Gateway mock berkontrak OpenAI-compatible, deterministik, atau mock bawaan. Profile loader mempertahankan pemeriksaan model/alias, otorisasi origin dan kuota. Jalur mock memakai tier gratis, tanpa discovery atau biaya. Tidak ada request AI eksternal dan belum ada verifikasi endpoint operator dari Cloud. OpenCode Go System One tetap memiliki kapabilitas decision yang terpisah dalam Gateway. Validasi proposal memerlukan route yang mendukung structured output. Instruksi opt-in untuk smoke provider lokal ada di runbook.

Tiga gate historis tetap berlaku. Pada tanggal pengukuran 8 Desember 2026 WIB, gate usia publikasi masih menunggu 10 Desember 2026 pukul 10.08.15,108030 WIB. Persetujuan dataset dan bukti native yang dipin adalah gate terpisah. Tidak ada akses HistData, native RC10 rebuild, pin baru, atau order broker. [Runbook](../v6/MISSION_22_RUNBOOK.md) · [Manifest bukti](../v6/MISSION_22_EVIDENCE.json)
