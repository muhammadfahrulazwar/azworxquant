# Laporan implementasi V6.1 Mission 15B

Mission 15B menambahkan alias identitas respons, penggunaan kredensial bersama dengan batas origin, meter subscription OpenCode Go, bukti sintetis khusus peran, dan smoke inference lokal satu percobaan. Baseline `0fcd0877571271560a447b04bdf8fe2dd3fb3714` diverifikasi pada cabang `feature/v6-integration-mvp`.

| Sasaran | Status | Bukti |
| --- | --- | --- |
| Alias model | COMPLETE | Alias immutable per profil. Mock mengirim `oc/deepseek-v4.1-flash-free` dan menerima alias terverifikasi `deepseek-v4.1-flash-free`. Profil lain menolak alias tersebut. |
| Kredensial dan custom gateway | COMPLETE | Key yang sama hanya dapat digunakan lintas profil jika trust boundary, skema, host, port dan autentikasi sama. Path kustom, discovery, allowlist manual dan penolakan redirect tetap tercakup pengujian. |
| Anggaran subscription dan usage Go | COMPLETE — mock | Reservasi atomik memakai plafon terendah dari tier subscription pada origin yang sama. GET Go mengurai tiga meter dan memblokir inference ketika meter habis, tidak tersedia, atau kedaluwarsa. |
| Bukti sintetis per peran | COMPLETE | Council memakai hitungan development, kategori struktur tetap, perubahan close sintetis dan indikator risiko berupa angka. Setiap peran mendapat proyeksi berbeda. |
| Smoke launcher | COMPLETE — mock | Satu provider dan model, izin endpoint dan biaya, key lokal, satu attempt tanpa retry atau fallback, serta metadata respons tervalidasi. |
| Verifikasi API live dan tagihan provider | PENDING | Memerlukan otorisasi dan key lokal. API usage Go memberi snapshot persentase dan waktu reset. API tersebut tidak memberi tarif per request, tagihan sekarang, atau posisi sakelar Extra Usage. |
| Admisi historis | BLOCKED | Tiga gate tetap terpisah. Tenggat publikasi native tetap 10 Desember 2026 10:08:15.108030 WIB. |

Penggunaan lokal dan provider dilaporkan terpisah. Penghitung lokal merupakan batas konservatif per origin, sehingga akun independen pada origin yang sama ikut berbagi plafon. Konfigurasi Go subscription mensyaratkan konfirmasi Extra Usage dimatikan oleh operator. Estimasi nano-USD berasal dari harga yang ditinjau operator dan token yang direservasi atau dilaporkan. Retry tetap dikenakan reservasi dan launcher smoke menonaktifkannya.

Alias dan penerimaan key bersama hanya berada di schema v2. Adapter legacy tetap dalam regresi Mission 01–15. Tidak ada dependensi baru. Protokol yang belum diimplementasikan tetap ditolak. Forecasting, embedding dan keputusan tetap observasional. Sesi Cloud menjalankan pengujian transport mock tanpa inference provider nyata, panggilan berbayar, build RC10, pin admisi, atau replay historis.

## Hasil pengujian Cloud

| Suite | Total | Lulus | Skip | Gagal |
| --- | ---: | ---: | ---: | ---: |
| Unittest standar | 211 | 196 | 15 | 0 |
| Intelligence dan browser wajib | 211 | 198 | 13 | 0 |
| Regresi baru Mission 15B | 10 | 10 | 0 | 0 |

Suite wajib melewati 2 tes kandidat DuckDB, 5 kandidat NautilusTrader, 5 RC10 terisolasi dan 1 engine opsional. Suite standar juga melewati pengujian yang membutuhkan aset browser atau NetworkX. Suite wajib memakai fixture yang disetujui dan Chromium headless melalui Playwright.

Untuk memilih provider, mengisi key lewat prompt tersembunyi, dan menjalankan satu percobaan dari laptop, lihat runbook. [Runbook](../v6/MISSION_15_RUNBOOK.md) · [Kontrak OpenCode Go](https://opencode.ai/docs/console/go/#usage) · [Bukti Mission 15B](../v6/MISSION_15B_EVIDENCE.json) · [Draft PR #2](https://github.com/muhammadfahrulazwar/azworxquant/pull/2)
