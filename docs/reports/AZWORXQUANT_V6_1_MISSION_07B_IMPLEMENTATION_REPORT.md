# AzworxQuant V6.1 — Laporan Mission 07B

7 Desember 2026. Persiapan build dan review dataset pada commit `d0c1da2c7d60493f2a216bf9a35de591cfcb6a00`. [Draft PR #2](https://github.com/muhammadfahrulazwar/azworxquant/pull/2)

## Putusan engine

**Waktu paling awal untuk retry adalah 10 Desember 2026, 03:08:15.108030 UTC atau 10:08:15.108030 WIB.** API crates.io mencatat publikasi serde_json 1.0.157 pada 7 Desember 2026, 03:08:15.108030 UTC. Sparse index mengonfirmasi timestamp pada resolusi detik, checksum `debc07d7854b58dfc9e9b75c1ed833dbc8fa7e5a1458fc0c7e33d217567eb9cc`, dan status tidak ditarik. Batas tiga hari dihitung dari timestamp API. Build asli terhenti pada Cargo resolver. Preflight baru mengecek umur dan identitas pin sebelum job build dapat dimulai. Tidak ada retry kompilasi dini atau perubahan atas aturan usia Cargo. PyPI masih menampilkan 1.231.0 sebagai rilis stabil serta RC10 sebagai kandidat V2 tertinggi. [Metadata publikasi](https://crates.io/api/v1/crates/serde_json/1.0.157) · [Sparse index](https://index.crates.io/se/rd/serde_json) · [Build sebelumnya](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47805305216)

Workflow lanjutan disiapkan untuk membandingkan lock awal dan hasil resolusi, menolak perubahan di luar serde_json, dan merekam patch serta Rust upstream yang dipin. Maturin 1.10.2 dipin dengan hash wheel. Pemeriksaan meninjau fitur root, closure sumber target, SBOM CycloneDX sumber, metadata lisensi dan advisori OSV. Closure sumber tetap perlu ditinjau terhadap bukti ELF, dan kewajiban lisensi transitif perlu dikonfirmasi sebelum distribusi. Pipeline akan mencatat SHA-256 wheel, memverifikasi bahwa modul native venv cocok byte demi byte dengan wheel yang baru dibangun, lalu menjalankan suite presisi, recovery dan risiko serta tujuh skenario paritas dengan venv V1 terpisah. Hasil build, lock final, audit binary dan tes wheel baru masih menunggu retry.

Setelah usia minimum terpenuhi, ulangi **seluruh run** agar preflight ikut dijalankan. Ini tidak mengaktifkan admission otomatis.

```bash
gh run rerun 47806856124 --repo muhammadfahrulazwar/azworxquant
```

## Putusan data dan keterbatasan waktu event

Arsip asli, normalisasi dan sidecar tetap privat. Tidak ada unduh ulang atau normalisasi ulang seluruh arsip. Kandidat 32.375 tick dan sidecar cocok dengan checksum Mission 07. Draft receipt mengikat keduanya, checksum ZIP dan CSV asal, manifest kebijakan, hak privat lokal, sesi, dan asumsi native-exact. Field reviewer, tanggal persetujuan dan bukti izin sengaja kosong. Reviewer manusia perlu meninjau bukti, mengisi receipt yang sah dan mengikat checksum receipt pada manifest impor. [Draft receipt](../v6/MISSION_07B_DATASET_REVIEW_DRAFT.json)

- **Resolusi yang terlihat satu detik.** Seluruh timestamp mempunyai fraksi milidetik `000`. Ada 3.583 timestamp unik dengan 3.566 selang satu detik, 15 selang dua detik dan satu selang tiga detik.
- **Skenario tie-break.** Sebanyak 3.530 timestamp berisi quote berbeda, maksimum 21 baris pada satu timestamp. Membalik urutan di dalam kelompok akan mengganti quote terakhir pada 3.498 kelompok. Selisih maksimum antara quote pertama dan terakhir ialah USD 1,921 untuk bid, USD 1,830 untuk ask dan USD 0,480 untuk spread. Pengukuran ini berada pada level quote. Dampak order, fill dan P&L belum diuji.
- **Interpretasi latensi.** 100 ms merupakan parameter simulasi. Feed tidak mengamati urutan kedatangan atau waktu eksekusi intra-detik. Perbandingan biaya dan tie-break perlu dilaporkan sebagai skenario saat gate pilot terbuka.

## Putusan pilot dan verifikasi

**Belum ada replay historis, inferensi historis, hasil P&L, atau dashboard historis.** Strategi, batas risiko dan gate ekonomi tetap berlaku. Suite referensi RC10 lokal lulus 21/21 dan verifikator modul berhasil mencocokkan wheel referensi yang sudah ada. Hasil tersebut tidak memberi bukti untuk build baru. Pilot yang menunggu kedua gate harus mencatat hasil nol trade jika terjadi dan tetap merupakan uji teknis satu jam. [Preflight dan calon build](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47806856124) · [Foundation CI](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47806870520) · [V6 CI](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47806870490)
