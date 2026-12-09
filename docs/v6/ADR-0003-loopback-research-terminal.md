# ADR V6-0003 — Terminal riset lokal via FastAPI

## Keputusan

Aplikasi opsional memakai FastAPI 0.165.2, Starlette 1.10.0, Uvicorn 0.56.0, Pydantic 2.14.4 dan 10 dependensi transitif. Semua artefak dipin dengan SHA-256. CLI core tetap tidak mengimpor FastAPI atau Uvicorn. Frontend memakai HTML, CSS, JavaScript dan aset Lightweight Charts 5.3.0 dari path yang disetujui serta hash yang sudah dipin.

Launcher bind `127.0.0.1` dengan satu proses Uvicorn, proxy headers dan access log nonaktif. Middleware mewajibkan Host dan alamat client loopback yang tepat. POST memakai origin yang sama, header `X-AQ-Local: 1`, JSON, dan maksimum 4 KiB. Cookie sesi bersifat HttpOnly dan SameSite Strict. Token launcher sekali pakai lewat fragmen yang dihapus sebelum navigasi. Tidak ada CORS wildcard, CDN runtime, atau endpoint evaluasi kode/SQL.

Satu worker synthetic memilih tiga workflow allowlisted. SQLite menyimpan state, log tahap dan deduplikasi. Child process mempunyai batas wall 90 s, batas OS Unix 60 s CPU dan 3 GiB address space, serta hook Python untuk menolak eksekusi jaringan. Windows menggunakan satu worker dan batas wall. Job yang terputus ditandai failed saat startup. File bukti dibuka read-only dengan path terbatas, dan loader yang sudah ada memeriksa seal. Frontend merender data sebagai teks.

Provider settings memvalidasi file lokal dan meredaksi key. Mode remote dan paid tetap berada pada workflow operator yang terpisah. Seluruh job terminal memakai fixture sintetis yang dipin dan scope riset offline. Tiga gate admisi tetap dievaluasi secara independen.

## Review pasokan

Lockfile memuat 14 distribusi dan 17 wheel kandidat dari release PyPI resmi. Hash tiap wheel cocok dengan metadata rilis. Verifikasi attestation publisher berhasil untuk 8 wheel; 9 wheel lainnya tidak memiliki provenance PyPI yang tersedia pada audit. Penggunaan dibatasi pada aplikasi loopback lokal. Query OSV atas semua 14 versi tidak menemukan advisory pada saat pengecekan.

| Paket | Lisensi |
| --- | --- |
| FastAPI, Pydantic, pydantic_core, anyio, h11, annotated-doc, annotated-types, typing-inspection | MIT |
| Uvicorn, Starlette, click, idna | BSD-3-Clause |
| opentelemetry-api | Apache-2.0 |
| typing_extensions | PSF-2.0 |

Wheel Linux dan Windows diverifikasi hash sesuai target CPython 3.12/3.13. Runtime diuji di Linux. Tidak ada telemetry exporter atau paket Uvicorn extras yang dipasang oleh lockfile terminal. Rinci provider source, status attestation, dan hasil OSV tersedia di manifest. [FastAPI release](https://github.com/fastapi/fastapi/releases/tag/0.165.2) · [Uvicorn release](https://github.com/Kludex/uvicorn/releases/tag/0.56.0)
