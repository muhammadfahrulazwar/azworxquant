# Mission 26 — Model forecast

| Model | Keputusan dan syarat |
| --- | --- |
| Last-close dan moving average | Baseline CPU tanpa dependency baru, satu horizon dengan maksud yang sama untuk seluruh model. Last-close menyatakan prediksi tanpa perubahan. |
| Chronos-Bolt Tiny | Model existing dengan source revision dan bobot terpin. Inference CPU aktual dijalankan kembali. Membaca enam close bar pada setiap origin lalu menghasilkan p50 dan p10–p90. |
| TimesFM 2.5 | Kandidat eksplorasi. Repository resmi menyebut 200 juta parameter dan head kuantil opsional yang menambah 30 juta parameter. Source serta bobot sampai 2.5 memakai Apache-2.0 menurut dokumentasi. Bobot 3.0 memiliki lisensi terpisah. Belum ada benchmark setara atau pin artefak dalam repo ini. [Dokumentasi](https://github.com/google-research/timesfm) |
| Kronos Mini | Kandidat 4,1 juta parameter dengan tokenizer terpisah dan antarmuka OHLC(V) probabilistik. Source repo memakai MIT. Bobot/tokenizer, semantik OHLC, distribusi model, seed sampling dan kontaminasi data training perlu ditinjau sebelum evaluasi yang sebanding. [Dokumentasi](https://github.com/shiyu-coder/Kronos) |

TimesFM dan Kronos tidak dipasang. Tidak ada hasil runtime yang diklaim untuk kedua kandidat. Gunakan beberapa regime, horizon dan interval dengan cutoff yang sama sebelum mengambil keputusan tambahan.
