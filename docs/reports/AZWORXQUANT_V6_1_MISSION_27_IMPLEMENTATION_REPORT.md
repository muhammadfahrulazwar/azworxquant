# AZWORXQUANT V6.1 — Laporan implementasi Mission 27

## Penyebab kegagalan Mission 22B

Estimator lama menghitung kapasitas dari payload Terminal dan batas output. Broker menahan 1.132 token, lalu menerima laporan 1.480 token dan biaya nol. Selisih 348 token melewati reservasi walaupun batas sesi 16.384 belum tercapai. Bukti historis tidak menunjukkan pembagian selisih antara prompt tambahan, reasoning, atau aktivitas routing. Reproduksi sintetis memakai 1.094 token prompt dan 386 token completion. Rincian 200 token reasoning merupakan data mock dan sudah termasuk dalam completion.

## Perubahan dan hasil

Broker kini menjadi otoritas reservasi untuk worker Terminal. Broker dan Gateway menggunakan kontrak estimasi dan rekonsiliasi yang sama. Broker menahan kapasitas secara transaksional sebelum transport, lalu membukukan penggunaan valid. Permintaan yang terputus, duplikat, tidak terkonfirmasi, atau melampaui kapasitas tetap tunduk pada ledger dan batas keras. Field baru menyatakan estimasi, reservasi, pelaporan, pembebanan, reasoning, biaya, status, route, model respons dan latensi. Profil lama memakai headroom nol; profil yang dibuat oleh **Save & Connect** memakai default 512 token. Jumlah ini dapat diubah dalam batas yang disetujui.

| Kasus sintetis | Estimasi | Reservasi | Token dilaporkan dan dibebankan | Biaya dilaporkan | Hasil |
| --- | ---: | ---: | ---: | ---: | --- |
| Reproduksi Mission 22B | 1.132 | 1.132 | 1.480 | USD 0 | `provider_usage_overage` |
| Kapasitas disetujui sebelum transport | 1.132 | 1.644 | 1.480 | USD 0 | Lolos |
| Siklus tujuh peran, total | 7.117 | 14.285 | 10.360 | USD 0 | 1 siklus, 6.024 token tersisa |

Siklus lengkap menggunakan headroom 1.024 per permintaan dengan batas sesi tetap 16.384 token. Ketujuh respons melampaui estimasi awal dan tetap masuk reservasi masing-masing. Latensi tugas lokal sekitar dua detik; total transport mock sekitar satu milidetik. Pengukuran ini berasal dari satu tes Chromium dan tidak mewakili latensi 9Router. Nilai presisi tersedia pada berkas bukti.

Council mengumpulkan bukti pasar, struktur, makro dan forecast sintetis dengan batas waktu pengetahuan. Ketujuh peran selesai, lalu proposal melewati validasi deterministik, eksperimen, evaluasi, kritik dan refleksi. Eksperimen yang dijalankan tidak membuka transaksi dan dicatat sebagai kegagalan riset. Sesi Chromium kedua mengambil episode pengembangan terverifikasi. Regresi Mission 26 juga memastikan kandidat gagal yang kompatibel tidak diulang dan holdout tidak masuk payload Council. Forecasting Lab membandingkan horizon 1, 2 dan 4 menit pada 30 origin pengembangan yang sama di lima rezim sintetis menggunakan baseline statistik.

## Penerimaan dan batas bukti

Pemeriksaan discovery, inferensi mock dan inferensi eksternal ditampilkan sebagai status berbeda. Uji Cloud memakai transport sintetis dengan route dan alias model yang disetujui. Inferensi Windows dan 9Router memerlukan otorisasi terpisah. Jalankan prosedur pada [runbook](../v6/MISSION_27_RUNBOOK.md) dan gunakan [kontrak kompatibilitas](../v6/PROVIDER_COMPATIBILITY_AND_ACCOUNTING.md) untuk membaca diagnostik. Seluruh gate historis dan kebijakan risiko tetap berlaku.

### Regresi lokal

Sebanyak 338 tes ditemukan. 325 lulus, 13 dilewati dan nol gagal dalam 132.162 detik. Chromium bersifat wajib. Skip meliputi NautilusTrader terisolasi, RC10, engine kandidat opsional dan tes khusus Windows.

### GitHub Actions

GitHub Actions memiliki kendala penagihan pada baseline cabang. Verifikasi lokal menjalankan Chromium wajib. Hasil runner yang tertahan penagihan dicatat terpisah dari hasil pengujian kode pada Draft PR #2.

## Bukti

[Laporan mesin](../v6/MISSION_27_EVIDENCE.json) · [Desktop](../v6/mission27/gateway-desktop.png) · [Mobile](../v6/mission27/gateway-mobile.png)
