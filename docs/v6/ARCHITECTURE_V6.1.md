# Arsitektur V6.1

Alur replay menggunakan fixture CSV XAU/USD → parser UTC/Decimal → quote bid/ask NautilusTrader → agregasi bar bid M1/M5/M15. Strategi S0 atau S1 dan kebijakan risiko yang sudah ada menangani keputusan. Venue CASH sintetis menangani pencocokan dan biaya. Replay memeriksa hasil engine terhadap kas dan status posisi internal.

Agregator meneruskan bar tertutup ke pengamat struktur. Setiap timeframe menyimpan tiga bar berurutan dan level pivot terakhir per arah. Bar kanan mengonfirmasi pivot dan FVG. Penutupan melewati level mengonsumsi pivot dan mencatat BOS atau CHoCH menurut arah break sebelumnya. Wick yang menembus level dengan penutupan kembali mencatat sweep. Interval kosong mereset state struktur timeframe terkait. Pembentukan sinyal S1 tetap mengikuti EMA dan konteks bar tertutup.

Setelah replay sukses, CLI menyerialkan hasil dan event ke JSON dengan schema 1. SQLite menyimpan JSON dan SHA-256 menggunakan transaksi dan primary key unik. Pengulangan identik memakai baris yang sama. Arsip dibuka ulang setelah restart proses. Pencatatan meliputi seluruh hasil replay final dan belum mendukung resume order intra-run.

```bash
AQ_MODE=paper python -m azworxquant.v6.research /tmp/xau-research.sqlite
AQ_MODE=paper python -m azworxquant.v6.research /tmp/xau-research.sqlite --kill-switch
```

Gunakan venv wheel yang dijelaskan pada [panduan V6](README.md). Simpan SQLite di luar checkout. CLI memakai fixture bawaan. Kandidat RC10, referensi SMC dan repositori agen berada di luar lingkungan aktif. Audit hook CLI menolak koneksi socket Python. Isolasi native tetap bergantung pada lingkungan.

## Mission 15 — Universal AI Gateway

Konfigurasi v2 menambah registry sesi dengan profil immutable, rute per peran dan ledger request, token, serta biaya. Runtime mengekstrak hitungan dari bukti ledger development yang lolos verifikasi. Adapter hanya menerima proyeksi numerik tersebut. Ini mengurangi permukaan eksfiltrasi dibanding pengiriman objek riset lengkap. Satu sesi mempunyai satu set credential snapshot dan satu kunci cache unik. Jalur default tanpa konfigurasi tetap offline.

Transport langsung memilih satu alamat hasil resolusi yang telah dicek, mempertahankan verifikasi TLS terhadap hostname profil dan menolak redirect. Model eksternal harus berasal dari allowlist dan, bila discovery dikonfigurasi, hasil verifikasi model sesi. Mode berbayar memerlukan plafon penyedia, plafon sesi, tarif tervalidasi dan izin runtime eksplisit. Lihat [runbook Mission 15](MISSION_15_RUNBOOK.md).
