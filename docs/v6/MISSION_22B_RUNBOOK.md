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
2. Simpan API key di environment variable operator (sesuai `api_key_env_var` pada profil) atau masukkan melalui endpoint sesi `POST /api/v1/providers/secret` (hanya tersimpan di memori proses supervisor).
3. Luncurkan Terminal dengan flag opt-in eksplisit:

```powershell
.\tools\launch_terminal.ps1 -ProviderConfig "$env:LOCALAPPDATA\AzworxQuant\provider.json" -AllowExternal
```

Tambahkan `-AllowPaid` hanya jika profil menggunakan mode `budget-controlled` dengan batas biaya eksplisit.

## 2A. Konfigurasi Gateway Otomatis (Tanpa Pemilihan Model Manual)

Operator cukup menyediakan **API base URL** (misalnya `http://127.0.0.1:20128/v1` untuk 9Router atau gateway OpenAI-compatible lainnya) dan **API key** sesi:

- `test_gateway_connection(base_url, api_key)` memverifikasi koneksi (`GET /models`), mengembalikan pesan error yang jelas untuk `authentication_failed` (401/403), `rate_limited` (429), atau `unavailable_route`, serta otomatis me-resolve identifier routing yang didukung gateway.
- `build_gateway_config(...)` menghasilkan konfigurasi Gateway schema v2 untuk seluruh 7 peran Council dalam mode `free-only` atau `budget-controlled`.
- Smoke test Stage B interaktif (1 permintaan terstruktur, tanpa retry/fallback, prompt key tersembunyi):

```powershell
.\tools\stage_b_smoke.ps1
```

## 3. Batas Keamanan

- Worker riset (`terminal_worker.py`) tetap menjalankan `sys.addaudithook(deny_network)` untuk seluruh jenis job.
- Komunikasi eksternal hanya melewati broker IPC di supervisor (`terminal_jobs.py`, `terminal_broker.py`) ketika `external_authorized=True`.
- Kredensial tidak pernah diteruskan ke `child_env` worker, database SQLite, log, atau artefak riset.
- Ketiga gate admisi historis XAU/USD tetap tertutup secara independen.


## 4. Verifikasi Cloud dengan fixture loopback

Aktifkan variabel `AQ_REQUIRE_*` dan aset grafik terverifikasi sesuai [runbook Mission 20](MISSION_20_RUNBOOK.md). Jalankan dari root repo:

```sh
AQ_22B_TRACE=/tmp/mission22b-trace.jsonl python -m unittest discover -s tests -v
```

Gunakan path trace baru di luar checkout untuk setiap run. Tes Mission 22B membuka provider HTTP sintetis pada port loopback sementara dan tidak memerlukan key operator. Trace memuat stop terminal, error broker, Council dan hasil validasi proposal. Gunakan `Resume session` hanya untuk job yang dapat dipulihkan. Council yang terputus tidak mengulang percobaan provider yang belum pasti.
