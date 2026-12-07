# Paket review owner: dataset HistData XAU/USD November 2026

Status: **pending-human-review**. Dokumen ini tidak berisi persetujuan. Hanya owner yang dapat mengisi kolom bertanda OWNER.

## Identitas dataset (terverifikasi dengan hash, data tetap di luar repo)
| Item | Nilai |
| --- | --- |
| ZIP sumber | `34cfc9f2412e88ba345692077e952b4c34f17a011af0eb7b2fbac34165ec075f` |
| CSV sumber | `cfe21e5e20070d99d611d55db87a581a0747ee1b1273601676484f86c1d7f758` |
| `normalized.csv` | `b0c40818a9267369172fca452197aca1fe0f0fc1b69dd5d59ea7c18bdfee4d72` (32.375 baris) |
| `source-ordinals.txt` | `063f855409fce8d4329aa6fba862f9cf58bf5a051a3fe0d59779e9e1a8df8429` |
| `quality.json` (dengan `--status-member`) | `e3dc4f0eb1cda9cef9ebcbb57d7cb51b7271c5af1acbb52b11f0aa6816e3c48d` |
| Sesi | 2026-11-02 09:00-10:00 EST tetap (UTC-5) = 14:00-15:00Z |

## Bukti hak data (OWNER wajib memverifikasi)
- `rights_ref` saat ini: `https://www.histdata.com/f-a-q/`. Ini hanya tautan FAQ, bukan salinan syarat penggunaan yang Anda terima. Belum ada bukti bahwa Anda membaca dan menerima syarat tersebut.
- `rights_scope` yang diklaim: `local-research-and-retention` (pemrosesan riset lokal dan penyimpanan lokal). Belum diverifikasi terhadap syarat vendor, termasuk batas redistribusi dan penggunaan komersial.
- OWNER mengisi: `approved_by`, `reviewed_at` (UTC), `permission_evidence` (mis. tangkapan/arsip syarat yang berlaku pada tanggal unduh dan bukti Anda berhak mengunduh).

## Asumsi spesifikasi instrumen (OWNER wajib menyetujui atau mengoreksi)
`instrument_spec_ref` masih kosong. Asumsi yang saat ini tertulis atau tersirat:
| Asumsi | Nilai draft | Catatan |
| --- | --- | --- |
| Zona waktu sumber | EST tetap UTC-5 | Tidak ada DST. Perlu konfirmasi dokumentasi vendor. |
| Waktu terima | tidak ada | Hanya waktu kejadian. Tidak ada bukti latensi nyata. |
| Presisi harga | 6 desimal, tick riset 0,000001 USD | Semua 32.375 baris berakhiran `000`: resolusi nyata kuotasi 0,001. Dengan tick 0,000001, slippage 1 tick hampir nol. Perlu keputusan tick yang realistis. |
| Kuantitas | 1 oz, step 1 oz | Asumsi riset. |
| Komisi | 0,25 USD per fill | `broker_terms_verified = false`. |
| Latensi | 100 ms | Skenario sintetis, bukan pengukuran. |
| Pemisahan dev/holdout | default 14:30:00Z | Pilihan saya sebagai default, bukan keputusan owner. Setelah holdout dibuka, hasilnya dianggap sudah terlihat. |

## Temuan yang mempengaruhi kelayakan replay (tidak saya ubah)
- Harga sesi sekitar 3.937 USD/oz, sedangkan `max_notional` default 2.500 USD dengan kuantitas 1 oz. Order berpotensi seluruhnya ditolak risk gate. `max_spread` default 0,40 USD, sementara spread terlihat sekitar 0,39-0,47 USD pada baris awal. Melonggarkan batas risiko bukan wewenang saya; keputusan ada pada owner dan harus dicatat sebelum holdout dibuka.
- Kualitas sesi 2026-11-02: 367 baris terlambat (maks 1.000 ms), gap maks 3.000 ms, 0 baris invalid/crossed, 689 baris dipindah saat normalisasi, 3.498 timestamp dengan kuotasi pertama dan terakhir berbeda. Duplikat dipertahankan.
- Gap istirahat vendor (3.595-3.596 detik) dilaporkan oleh berkas status vendor, tetapi berada di luar jendela sesi ini.

## Prasyarat teknis di luar persetujuan owner
Gate evidence native belum terpenuhi (tidak ada pin). Lihat `docs/v6/MISSION_14_NATIVE_EVIDENCE_PROCEDURE.md`.
