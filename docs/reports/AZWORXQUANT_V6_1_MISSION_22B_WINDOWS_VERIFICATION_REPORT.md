# Laporan Verifikasi Windows — AzworxQuant V6.1 Mission 22B

**Tanggal:** 8 Desember 2026  
**Branch:** `feature/v6-integration-mvp`  
**Baseline:** `2971650ff45623daea9c6a5fe4437479baaf8b01`  
**Lingkungan:** Windows (PowerShell 5.1, Python 3.13.17, `.venv`, Microsoft Edge, WSL2 `Ubuntu-24.04`)

## 1. Ringkasan Implementasi

Mission 22B mengintegrasikan jalur eksekusi AI eksternal terotorisasi (`configured-external`) ke dalam Research Orchestrator dan AzworxQuant Terminal tanpa melemahkan isolasi jaringan worker:

1. **Batas Keamanan & Broker Provider (`terminal_worker.py`, `terminal_jobs.py`):**
   - `sys.addaudithook(deny_network)` tetap aktif untuk seluruh worker, termasuk `configured-external`.
   - Worker berkomunikasi melalui broker file-based (`broker_req.json` / `broker_resp.json`) di supervisor `Jobs._run`, sehingga API key tidak pernah masuk ke `child_env` worker atau artefak riset.
   - Mode `configured-external` dinonaktifkan secara default (`external_authorized=False`, `paid_authorized=False`).
2. **Integrasi AI Gateway (`research_intelligence.py`, `orchestrator.py`):**
   - Menambahkan `external_profile_binding` dan `external_council` yang mendukung mode `free-only`, `subscription-allowed`, dan `budget-controlled` (dengan otorisasi eksplisit).
   - Model dengan pricing `unknown` gagal tertutup (*fail closed*).
3. **Antarmuka Terminal & Launcher Windows (`terminal.py`, `terminal.js`, `tools/launch_terminal.ps1`):**
   - Menambahkan opsi `Authorized external AI` pada UI Research Orchestrator, flag CLI `--allow-external` dan `--allow-paid`, serta endpoint sesi `POST /api/v1/providers/secret` (hanya tersimpan di memori proses).
   - Memperbarui `tools/launch_terminal.ps1` dengan deteksi `.venv`, pemeriksaan dependensi, deteksi port loopback aktif, workspace persisten di `%LOCALAPPDATA%\AzworxQuant\terminal_workspace`, dan mode offline default.

## 2. Hasil Pengujian & Verifikasi

- **Mission 22 (`tests/test_v6_mission22.py` dengan `AQ_PLAYWRIGHT_CHANNEL=msedge`):** 9 lulus, 2 skip, 0 gagal.
- **Mission 22B (`tests/test_v6_mission22b.py`):** 5 lulus, 0 gagal (`test_external_disabled_by_default`, `test_jobs_reject_external_without_broker_or_auth`, `test_gateway_pricing_and_paid_authorization_guards`, `test_configured_external_council_end_to_end_and_failures`, `test_terminal_secret_endpoint_and_security_status`).
- **WSL2 & Chronos-Bolt:** Distribusi `Ubuntu-24.04` terverifikasi tersedia di WSL2.
- **Inferensi Live (Stage B & C):** **NOT EXECUTED** — menunggu otorisasi eksplisit pemilik dan entri kredensial lokal.
- **Admisi Historis XAU/USD:** Tetap tertutup (tidak ada perubahan pada gate admisi, dataset privat, atau batas risiko).

## 3. Perintah Peluncuran Windows

```powershell
.\tools\launch_terminal.ps1
```
