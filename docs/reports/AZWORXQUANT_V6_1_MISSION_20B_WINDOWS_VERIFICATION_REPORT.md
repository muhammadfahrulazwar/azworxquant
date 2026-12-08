# Laporan Verifikasi Windows Lokal & Kesiapan Self-Hosted CI — V6.1 Mission 20B

**Cabang:** `feature/v6-integration-mvp`  
**Commit baseline:** `f7bc85fced2dc3422a7503dec20ae19304bf3e90`  
**Tanggal:** 8 Desember 2026  

## 1. Lingkungan Windows Lokal

- **OS:** Microsoft Windows 11 Home Single Language (10.0.26300, Build 26300, 64-bit)
- **CPU:** AMD Ryzen 5 5500U with Radeon Graphics (6 core, 12 logical processor)
- **RAM:** 7,33 GiB total
- **Disk C:** 206,16 GiB bebas
- **PowerShell:** 5.1.26100.10068 (Desktop)
- **Git:** `git version 2.56.1.windows.1` (`core.autocrlf=true`)
- **Virtualisasi Firmware:** Aktif (`VirtualizationFirmwareEnabled = True`)
- **WSL2:** `Ubuntu-24.04` (Stopped, v2) dan `docker-desktop` (Stopped, v2)
- **Interpreter Python yang diuji:**
  - CPython `3.12.16` (diinstal via `uv python install 3.12`)
  - CPython `3.13.17` (`C:\Users\HP\AppData\Local\Programs\Python\Python313\python.exe`)

Konfigurasi 9Router dan data historis privat tidak diubah atau diakses.

## 2. Masalah Khusus Windows & Perbaikan

1. **Ketidakcocokan hash fixture akibat `core.autocrlf=true`:**
   - Pada Windows, Git mengonversi `LF` ke `CRLF` saat checkout pada `fixtures/macro_development_v1.json` dan `fixtures/strategy_lab_v1.json`.
   - **Perbaikan:** Menambahkan `.gitattributes` (`fixtures/*.json text eol=lf`, `fixtures/*.jsonl text eol=lf`) dan mempertahankan verifikasi checksum `read_bytes()` yang ketat di `azworxquant/v6/macro.py` dan `azworxquant/v6/strategy_lab.py`.
2. **Race cleanup `.owner.lock` di Windows:**
   - Pada `JobStore.close()` (`azworxquant/v6/terminal_jobs.py`), `msvcrt.locking(..., msvcrt.LK_UNLCK, 1)` kini dipanggil eksplisit sebelum menutup `self._owner`. Uji `test_typed_authorized_api_and_historical_gates` lulus 5/5 pengulangan berturut-turut.
3. **Konfigurasi channel browser opsional (`AQ_PLAYWRIGHT_CHANNEL`):**
   - Menambahkan dukungan opsional `AQ_PLAYWRIGHT_CHANNEL=msedge` pada suite browser `test_v6_mission15.py`–`test_v6_mission20.py` sambil mempertahankan Chromium bawaan sebagai default CI.

## 3. Hasil Regresi & Lane CI Windows

| Lane | Python | Hasil | Durasi | Catatan |
| --- | --- | --- | --- | --- |
| `python -m tools.self_hosted_ci foundation` | 3.12.16 | **LULUS** (`EXIT=0`) | 348,21 dtk | Suite `intelligence`: 270 total, 248 lulus, 22 skip, 0 gagal |
| `py -3.13 -m tools.self_hosted_ci foundation` (awal) | 3.13.17 | 247 lulus, 22 skip, 1 error (`EXIT=1`) | 280,06 dtk | 1 error transien `WinError 32` pada `jobs\.owner.lock` di `test_typed_authorized_api_and_historical_gates` (sudah diperbaiki, 5/5 lulus) |
| `py -3.13 -m tools.self_hosted_ci browser` (Chromium) | 3.13.17 | Timeout (`EXIT=1`) | 1.109,50 dtk | `playwright install chromium` timeout 600 dtk karena `ECONNRESET` dari `cdn.playwright.dev` |
| Suite wajib browser (`AQ_PLAYWRIGHT_CHANNEL=msedge`) | 3.13.17 | **LULUS** (`EXIT=0`) | 147,74 dtk | **270 total, 258 lulus, 12 skip, 0 gagal** menggunakan Microsoft Edge terisolasi + Lightweight Charts 5.3.0 |

Seluruh wheel yang dipin (`requirements-phase02-candidate.txt`, `requirements-v6-intelligence.txt`, `requirements-v6-analytics.txt`, `requirements-v6-terminal.txt`, `requirements-v6-browser.txt`) berhasil dipasang dan lulus `pip check` di venv terisolasi `aq20b-venv`. Aset Lightweight Charts 5.3.0 (`bundle.js` dan `LICENSE`) juga terverifikasi SHA-256.

## 4. Reproduksibilitas Eksperimen Sintetis (Mission 20)

Perintah:

```powershell
python -m tools.run_mission20_lab --workspace C:\Users\HP\AppData\Local\Temp\aq20b-batch
```

- **Total run:** 93 (9 development, 84 validasi, 0 holdout)
- **Kesetaraan numerik (`validation_net_usd`):** **Identik (`True`)** dengan `docs/v6/MISSION_20_EVIDENCE.json` dari Cloud Linux
- **Waktu batch:** 1,539 detik (durasi job 2,162 detik; throughput 60,41 run/detik)
- **Telemetri OS Windows:** `peak_rss_bytes = null`, `memory_limit_enforced = false` (karena modul `resource` hanya tersedia di POSIX)

## 5. Status Verifikasi Linux

`Ubuntu-24.04` (WSL2) tersedia dalam keadaan `Stopped`. Lane `audit` dan `engine` telah diselesaikan pada Cloud Linux untuk commit `f7bc85f`, sehingga tidak dijalankan ulang secara lokal.

## 6. Kesiapan Isolasi Runner Self-Hosted & Blocker GitHub

- **Status registrasi:** Runner GitHub self-hosted (`aq-windows-x64`, `aq-ubuntu-x64`) **belum** diregistrasi atau dieksekusi.
- **Penilaian isolasi:** WSL2 atau direktori terpisah pada laptop Windows pribadi operator **bukan** batas keamanan yang memadai karena masih dapat mengakses filesystem host (`C:\Users\HP`). Diperlukan VM disposable dengan akun non-privilese terdedikasi sesuai `docs/v6/SELF_HOSTED_CI_RUNBOOK.md`.
- **Blocker discovery workflow:** `.github/workflows/self-hosted-ci.yml` dan `.github/workflows/self-hosted-smoke.yml` baru ada di cabang `feature/v6-integration-mvp`. GitHub mensyaratkan definisi `workflow_dispatch` berada di default branch (`main`) agar dapat dideteksi.
- **Resolusi yang diusulkan:** Buat PR terpisah yang hanya menambahkan kedua file workflow manual tersebut ke `main` (tanpa menggabungkan Draft PR #2 atau mengubah required checks), lalu jalankan `gh workflow run self-hosted-smoke.yml --ref feature/v6-integration-mvp` dan `gh workflow run self-hosted-ci.yml --ref feature/v6-integration-mvp` dari VM runner disposable.

## 7. Batasan Proyek yang Dipertahankan

Tidak ada akses HistData privat, pembukaan gate admisi historis, perubahan pin admisi, build RC10 native, replay historis, inferensi AI berbayar, perubahan batas risiko, penggabungan Draft PR #2, atau pekerjaan Mission 21. Batas publication-age RC10 tetap **10 Desember 2026 pukul 10:08:15.108030 WIB**.
