# Laporan implementasi V6.1 Mission 20

**Strategy Research Lab** merupakan halaman ke-11 Research Terminal. Halaman menjalankan batch XAU/USD sintetis dengan API terautentikasi, konfigurasi grid terbatas, perbandingan fold, grafik ekuitas dan drawdown, sensitivitas eksekusi, riwayat, serta review Council. Baseline sebelum implementasi adalah `3877c6355b28ed101daf87e93faa3740884189ae` di cabang `feature/v6-integration-mvp`. [Draft PR #2](https://github.com/muhammadfahrulazwar/azworxquant/pull/2)

## Strategi dan validasi kausal

Registry menyediakan S0 cash, S1 EMA long/flat, S2 BOS/CHoCH, dan satu kandidat baru S3 mean reversion. S3 memakai jarak bid close ke rata-rata M1 sebanyak 3, 5, atau 8 bar, dengan ambang entry 12, 20, atau 30 sen. Range rata-rata dapat memblokir entry saat kondisi volatil. Fitur tambahan mencatat return 1 menit dan spread. Jalur strategi lama tetap tersedia. Lab memakai sinyal S1 dan S2 yang sudah ada dengan satu profil eksekusi referensi untuk semua pembanding. S0 ekuivalen dengan hasil cash jalur lama. S1 memakai sinyal yang sama, dengan timestamp fill yang mengikuti profil eksperimen.

Empat sesi berisi 1.024 quote sintetis. Tiga fold memakai satu, dua dan tiga sesi development, masing-masing diikuti satu sesi validasi. Window direset saat gap dan antar sesi. Tidak ada fit normalisasi, label prediktif, atau data holdout yang diproses. Setting dibekukan sebelum evaluasi. Grid default memilih lookback 3, 3 dan 8 pada ambang 20 sen. Uji negatif menolak fold terbalik, duplikasi sesi, overlap, dan data pada batas holdout. Uji prefix memastikan bar dan fitur lama tidak berubah ketika quote lebih baru ditambahkan.

## Hasil eksperimen

Batch default menjalankan 9 trial development dan 84 trial validasi. Angka berikut menjumlahkan net PnL USD dari tiga sesi dengan modal yang direset. Seluruh angka merupakan bukti rekayasa sintetis.

| Skenario | S0 | S1 | S2 | S3 |
| --- | ---: | ---: | ---: | ---: |
| Dasar | 0,00 | −1,41 | −6,04 | −6,85 |
| Spread tiga kali | 0,00 | 0,00 | 0,00 | 0,00 |
| Fee dua kali | 0,00 | 0,00 | 0,00 | 0,00 |
| Latency 1.250 ms | 0,00 | −1,23 | −5,76 | −6,64 |
| Quote hilang | 0,00 | −0,41 | −5,09 | −6,85 |
| Gerakan adverse | 0,00 | −1,09 | 0,00 | −7,63 |
| Kill switch | 0,00 | 0,00 | 0,00 | 0,00 |

S3 tidak bertransaksi pada fold pertama. Dua fold berikutnya menutup masing-masing empat trade dan menghasilkan −4,16 serta −2,69 USD. Maksimum drawdown pada kedua fold itu adalah 4,17 dan 3,07 USD. Nol PnL pada stres spread, fee dan kill switch berasal dari entry yang diblokir atau strategi yang inaktif. Latency mengubah quote fill dan dampaknya bergantung jalur harga sintetis. Win rate, profit factor dan rata-rata yang tidak terdefinisi ditampilkan kosong. Profil tidak mengisi order pada tick keputusan atau mengklaim likuiditas dari bid/ask.

Council deterministik mempertahankan tujuh peran dengan akses hanya ke sembilan trial development. Ringkasan mencatat lima trial merugi, empat inaktif dan 15 penolakan risiko. Kritik dan hipotesis terhubung ke satu episode `unvalidated`, pelajaran, Museum of Failures dan lima hubungan graph. Proposal mock diuji lokal dengan data sintetis. Validator menolak referensi validasi atau holdout, parameter di luar ruang yang disetujui, anggaran berlebih, dan field kode. Tidak ada panggilan LLM atau promosi strategi.

Batch pengulangan dari workspace baru menghasilkan ID dan payload numerik yang identik. Batch alternatif berisi 90 trial dengan lookback 3/8 dan dip 12 sen. S3 menghasilkan −8,79 USD pada skenario dasar alternatif. Perubahan tersebut memperlihatkan sensitivitas parameter pada fixture, dan tidak memberi dasar untuk menerima atau mempromosikan strategi.

## Review framework

Qlib menjadi referensi pemisahan fit, window dan evaluasi. AI Hedge Fund menjadi referensi kritik antarperan. HftBacktest dan LEAN memberi referensi pemisahan model eksekusi, latency, fee dan slippage. FinRL ditunda karena action dan accounting tidak sepadan dengan kontrak quote dan risiko yang ada. Empat repo berlisensi MIT dan LEAN Apache-2.0. Tidak ada paket, salinan kode, model atau engine upstream baru. Forecast, macro dan order-book tidak menjadi input aktif karena fixture ini tidak menyediakan observasi point-in-time yang sepadan atau kedalaman pasar. [Inventaris framework](../v6/MISSION_20_FRAMEWORK_INVENTORY.md) · [ADR metodologi](../v6/ADR-0005-bounded-strategy-research.md)

## Verifikasi dan pengukuran

| Suite | Total | Lulus | Skip | Gagal |
| --- | ---: | ---: | ---: | ---: |
| Baseline wajib Mission 19 | 260 | 249 | 11 | 0 |
| Mission 20 wajib, CPython 3.13.5 | 270 | 259 | 11 | 0 |
| Mission 20 core, CPython 3.12.14 | 270 | 241 | 29 | 0 |
| Uji baru Mission 20 | 10 | 10 | 0 | 0 |

Sebelas skip wajib mencakup lima tes kandidat NautilusTrader terisolasi, lima RC10 terisolasi dan satu replay dengan engine opsional. Suite core juga melewati dependensi dan browser opsional. Playwright menjalankan FastAPI loopback, membuka menu Strategy Research Lab, menjalankan batch, mengubah fold chart dan mengambil screenshot viewport 1440×1000 dan 390×844. Hash gambar dan daftar skip lengkap ada pada manifest.

Pada Cloud Linux, batch default membutuhkan 0,498 detik, dengan 0,385 detik untuk pemrosesan candle dan fitur, throughput 186,7 trial/detik, dan peak RSS worker 26,33 MiB. Durasi job adalah 0,739 detik termasuk startup worker, penyimpanan dan review. Database eksperimen memakai 581632 byte dan memory memakai 36864 byte. Median startup Terminal adalah 337,4 ms pada Mission 19 dan 337,5 ms pada Mission 20, masing-masing tujuh proses baru. Mission 20 tidak menambah footprint pemasangan dependensi.

Empat workflow Mission 19 berhenti sebelum langkah runner dengan anotasi pembayaran atau spending limit. Status commit Mission 20 diperoleh dari empat checks setelah push. [Actions baseline](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48019372124)

## Status admisi dan lingkup berikutnya

Ketiga gate tetap berlaku. Batas publication-age RC10 adalah **10 Desember 2026 pukul 10:08:15.108030 WIB**. Tidak ada akses HistData atau holdout privat, build RC10, perubahan pin admisi, integrasi broker, perdagangan live, akuisisi macro live, validasi Windows, merge, ataupun deployment. Untuk Mission 21 disarankan menguji kesetaraan semantik fill pada fixture yang sama dengan kandidat engine native yang sudah ditinjau ketika diizinkan, serta packaging Windows. Pengujian ekonomi dengan histori nyata memerlukan otorisasi terpisah.

[Runbook operator](../v6/MISSION_20_RUNBOOK.md) · [Manifest bukti](../v6/MISSION_20_EVIDENCE.json)

## Kesiapan CI self-hosted

Dua workflow manual menargetkan runner repo Windows dan Ubuntu x64. Keduanya hanya menerima dispatch pemilik dari cabang Mission 20. Workflow hosted dan required checks tetap dipertahankan. Actionlint lulus, dan driver diuji langsung di Cloud Linux. Pada Python 3.12 dan 3.13, suite core lulus 235 dari 270, kandidat biner 238 dari 270, dan intelligence 249 dari 270. Suite browser wajib lulus 259 dengan 11 skip. Audit memverifikasi sembilan wheel dan OSV mengembalikan nol temuan. Suite kandidat Nautilus lulus 170 dengan 26 skip. RC10 wheel publik khusus fixture meluluskan 21 tes dan tujuh skenario paritas terhadap V1 tanpa rebuild native atau admisi historis.

Runner GitHub self-hosted belum diregistrasi atau dieksekusi. Runtime Windows dan dispatch lokal memerlukan lingkungan operator. Definisi manual juga harus tersedia di default branch untuk discovery GitHub. [Runbook self-hosted](../v6/SELF_HOSTED_CI_RUNBOOK.md)
