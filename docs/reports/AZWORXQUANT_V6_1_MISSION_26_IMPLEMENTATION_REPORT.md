# Laporan Implementasi AZWORXQUANT V6.1 Mission 26

## Benchmark strategi sintetis

Batch `738c81e9e971b9eac363aaad981545e98b9c913f1833816e396c2368e728a1f3` menjalankan 93 trial dengan tiga fold walk-forward. Proyeksi baru memverifikasi pasangan sesi dan parameter beku serta membandingkan asumsi eksekusi tiap strategi dengan baseline fold yang sama. Engine dan batas risiko tetap utuh. Pemilihan parameter hanya melihat fold pengembangan yang lebih awal. Holdout tetap tertutup.

| Strategi | PnL base (USD simulasi) | Drawdown terburuk (USD) | Closed trades | Fold inaktif |
| --- | ---: | ---: | ---: | ---: |
| S0 Cash | 0,00 | 0,00 | 0 | 3 |
| S1 EMA | −1,41 | 1,74 | 2 | 2 |
| S2 Structure | −6,04 | 3,28 | 6 | 1 |
| S3 Mean reversion | −6,85 | 4,17 | 8 | 1 |

Lookback S3 yang dibekukan adalah 3 di dua fold dan 8 di satu fold, dengan satu perubahan antar-fold dan dip tetap 20 sen. PnL S3 pada latency 1.250 ms adalah −6,64 USD dan pada jalur quote adverse −7,63 USD. Wide spread dan high fees menghasilkan inaktivitas S3. PnL nol pada kondisi tersebut tidak menunjukkan perbaikan kualitas strategi. Atas fill yang sama, tambahan slippage 0,05 USD per sisi menghasilkan PnL S3 −7,65 USD. Ini uji sensitivitas biaya dengan path tetap. Efek pada sinyal dan eksekusi ulang belum diukur.

Terminal menampilkan ranking base scenario berdasarkan metrik yang dipilih, frekuensi transaksi, turnover, quote exposure, fold inaktif, chart equity/drawdown dan stabilitas parameter. Validasi adalah eksplorasi sintetis pada fixture yang sudah berulang kali dipakai. Tidak ada dasar promosi strategi.

## Forecast CPU pada origin yang sama

Seluruh angka memakai 57 origin pengembangan, konteks enam bar, dan horizon satu menit. Cache artefak Chronos diperiksa kembali terhadap source, bobot, dataset, konteks, waktu dan aktual. Inference CPU baru menghasilkan artefak tersegel.

| Model | MAE (USD) | RMSE (USD) | Akurasi arah | Cakupan forecast |
| --- | ---: | ---: | ---: | ---: |
| Last-close | 0,1500 | 0,1500 | 0,0% | 100% |
| Moving average | 0,3031 | 0,3476 | 33,3% | 100% |
| Chronos-Bolt Tiny | 0,1261 | 0,1457 | 57,9% | 100% |

Arah baseline last-close adalah nol, dan aktual pada origin fixture yang dinilai selalu bergerak. Interval p10–p90 Chronos memiliki cakupan sampel 100% terhadap nominal 80%, dengan lebar rata-rata 0,8887 USD. Ini hasil kalibrasi sampel sempit, dengan ketidakpastian generalisasi. Total inference 0,632 detik, sekitar 11,08 ms per origin, sesudah cold start 7,06 detik. Peak RSS proses Chronos 419,4 MiB. TimesFM dan Kronos ditinjau tanpa pemasangan. [Review model](../v6/MISSION_26_FORECAST_MODEL_REVIEW.md)

## Evidence reuse, akses dan CPI

Council dan Museum of Failures menyimpan review terverifikasi. Batch memperlihatkan lima trial pengembangan rugi dan empat inaktif. Episode memiliki lima tautan Knowledge Graph. Sesi Orchestrator deterministik menjalankan lookback 3. Sesi mock dengan episode kompatibel memilih lookback 5 dan tidak mengulang kandidat yang sudah diuji. Registry dan episode tetap menjadi sumber provenance. Ranking validasi tidak diteruskan sebagai bahan seleksi.

Blob ketentuan Binance Vision resmi cocok dengan pin repository. Bukti persetujuan operator yang eligible dan lingkungan privat yang eligible masih belum ada. Pemeriksaan kode dan dokumen menjaga pemisahan hak akses, retensi, konektivitas, dan admisi replay. Tidak ada request ke market endpoint dan nol data pasar nyata. [Keputusan operator](../v6/MISSION_26_OPERATOR_DECISION_PACKET.md)

Backup SQLite portabel menyimpan baseline BLS 34 baris dalam 73.728 byte. Readback dari salinan Cloud mengembalikan `before_release` dan nol request. Tes terkontrol memverifikasi bahwa reservasi dan waktu pertama teramati bertahan setelah transfer. CPI November belum diperoleh dalam misi ini. Verifikasi eksekusi Windows belum dilakukan. [Runbook](../v6/MISSION_26_RUNBOOK.md)

## Performa dan verifikasi

93 trial memerlukan 0,723 detik atau sekitar 129 trial/detik, dengan 26,6 MiB peak RSS dan 618.496 byte untuk SQLite eksperimen dan memori. Pengukuran berasal dari Cloud Linux. Baseline menghasilkan 314 lulus dan 13 skip dari 327 tes. Mission 26 menghasilkan 319 lulus, 13 skip, nol gagal dan nol error dari 332 tes. Aset desktop dan mobile berasal dari Chromium pada halaman Strategy Research Lab dan Forecasting Lab. [Manifest](../v6/MISSION_26_EVIDENCE.json)

Tiga gate admisi tetap berlaku. Tidak ada replay historis, akses HistData, rebuild RC10, order, atau inferensi LLM eksternal. Issue accounting token Mission 22B tetap backlog yang independen. Status hosted CI dilaporkan pada Draft PR #2 secara terpisah.

Cakupan yang disarankan untuk Mission 27 adalah memperluas pengujian multi-regime dan multi-horizon dengan origin yang sama, serta memverifikasi artefak prospektif CPI saat tersedia. Data pasar independen hanya masuk setelah hak akses dan retensi terbukti.
