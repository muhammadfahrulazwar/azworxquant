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

- Untuk 9Router Mission 22B, isi **Advanced Settings → Route / Model override** dengan `azworxquant`. **Test Connection** memverifikasi bahwa combo muncul di `/models` tanpa mengirim permintaan inferensi.
- Jika combo mengembalikan ID model upstream, isi **Allowed response model IDs for local combos** dengan daftar ID respons yang disetujui untuk combo tersebut. Terminal menolak ID yang berada di luar daftar.
- **Save & Connect** menyimpan profil tanpa kredensial di `gateway_provider.json` dalam workspace Terminal. Setelah restart, URL dan combo kembali terisi. Masukkan ulang API key sesi dan klik **Save & Connect** untuk mengaktifkan kembali broker pada peluncuran offline default.
- Untuk acceptance sintetis, pilih **Aligned market, macro and forecasts** dan **Authorized external AI** di Research Orchestrator. Set maksimum satu siklus, satu eksperimen, tujuh permintaan, 16.384 token, dan batas biaya yang telah disetujui. Periksa status tiap peran, validasi proposal, hasil eksperimen dan Research session history.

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
