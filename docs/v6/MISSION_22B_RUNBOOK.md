# Mission 22B — Windows Operator Integration & Authorized External AI Runbook

## 1. Peluncuran Terminal Windows (Mode Offline Default)

Gunakan launcher PowerShell berikut dari root repositori:

```powershell
.\tools\launch_terminal.ps1
```

Secara default, Terminal berjalan di loopback (`http://127.0.0.1:8788`), menggunakan workspace persisten di `%LOCALAPPDATA%\AzworxQuant\terminal_workspace`, dan memblokir seluruh inferensi eksternal (`provider_inference: offline-only`).

## 2. Mengaktifkan Mode Eksternal Terotorisasi (`configured-external`)

Untuk mengizinkan sesi riset 7-peran melalui AI Gateway:

1. Siapkan file konfigurasi provider di luar repositori (misalnya `%LOCALAPPDATA%\AzworxQuant\provider.json`) berdasarkan `configs/ai_gateway.example.json`.
2. Simpan API key di environment variable operator (sesuai `secret_env` pada profil) atau masukkan melalui endpoint sesi `POST /api/v1/providers/secret` (hanya tersimpan di memori proses supervisor).
3. Luncurkan Terminal dengan flag opt-in eksplisit:

```powershell
.\tools\launch_terminal.ps1 -ProviderConfig "$env:LOCALAPPDATA\AzworxQuant\provider.json" -AllowExternal
```

Tambahkan `-AllowPaid` hanya jika profil menggunakan mode `budget-controlled` dengan batas biaya eksplisit.

## 3. Batas Keamanan

- Worker riset (`terminal_worker.py`) tetap menjalankan `sys.addaudithook(deny_network)` untuk seluruh jenis job.
- Komunikasi eksternal hanya melewati broker file-based di supervisor (`terminal_jobs.py`) ketika `external_authorized=True`.
- Kredensial tidak pernah diteruskan ke `child_env` worker, database SQLite, log, atau artefak riset.
- Ketiga gate admisi historis XAU/USD tetap tertutup secara independen.
