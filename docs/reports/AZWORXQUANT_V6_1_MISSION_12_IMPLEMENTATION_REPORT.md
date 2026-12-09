# AzworxQuant V6.1 — Laporan Implementasi Mission 12

**7 Desember 2026.** Penyelesaian **Mission 12 — First AI Connection & Operator Validation** pada cabang `feature/v6-integration-mvp` (dimulai dari commit `7862c63c19cbec2adf0aa6917fe36b914852e318`). [Draft PR #2](https://github.com/muhammadfahrulazwar/azworxquant/pull/2)

## 1. Koneksi 9Router & Klasifikasi Model

Perintah `tools\launch_operator.ps1 -DiscoverModels` dan `-TestConnection` berhasil terhubung ke `http://localhost:20128/v1` (`"reachable": true`, **86 model terdeteksi**):

- **Model Berlabel Gratis (`*-free`, 15 model):** antara lain `oc/mimo-v2.6-flash-free`, `oc/deepseek-v4.1-flash-free`, `oc/glm-5.3-flash-free`, `oc/nemotron-3.5-lightning-free`, `oc/flint-40b-free`, `oc/iceman-free`, `oc/beam-free`.
- **Model Berbayar / Biaya Belum Terverifikasi (71 model):** seluruh model di bawah prefiks `qd/*`, `cbai/*`, `kimi/*`, `cu/*`, `gc/*`, `nvidia/*`, `mmf/mimo-auto`, `azwar9router`, dan `oc/big-pickle`.
- **Status Inferensi Eksternal Pertama:** **BLOCKED** — belum ada eksekusi inferensi karena owner belum memilih model spesifik dan belum mengaktifkan otorisasi (`external_inference_enabled=false`, `paid_usage_permitted=false`).

## 2. Perbaikan Keamanan Aktivasi Final

1. **Reservasi Token Sebelum Setiap Percobaan Keluar:** `self.tokens_used += reserved_tokens` dicatat sebelum `_http_json(...)` pada [ai_provider.py](../../azworxquant/v6/ai_provider.py), sehingga timeout dan error tetap memotong anggaran token.
2. **Batas Atas Token Berbasis Byte UTF-8:** `est_input_tokens = len(system_prompt.encode("utf-8")) + len(user_content.encode("utf-8"))` menggantikan perkiraan `len // 4`.
3. **Batas Sintetis Tak Dapat Dinonaktifkan:** `AIProviderConfig(authorized_synthetic_only=False)` dan `sanitize_context(..., authorized_synthetic_only=False)` ditolak (`ValueError`).
4. **Pengecualian ID Memori Privat:** `sanitize_context` hanya mengirim `prior_episode_count` dan `prior_regimes`, tanpa `prior_episode_ids` atau `observation_run`.
5. **Pengikatan Cache Council ke Provider & Model:** `run_structured_council` di [learning.py](../../azworxquant/v6/learning.py) mengikat cache pada `(experiment_id, provider_binding)` sehingga pergantian model/provider memicu evaluasi ulang yang tepat.
6. **Exit Code Non-Zero pada Kegagalan Koneksi:** `--test-connection` dan `--discover-models` di [runtime.py](../../azworxquant/v6/runtime.py) keluar dengan status `1` saat gateway gagal dijangkau.

## 3. Demonstrasi Aplikasi Lokal & Verifikasi Dashboard

Peluncuran `powershell -ExecutionPolicy Bypass -File tools\launch_operator.ps1 -OutputDir "$env:TEMP\azworx_m12_demo"` menghasilkan `dashboard.html` yang diverifikasi langsung di Edge/Playwright:
- `ready: true`, `#operator` & `#intelligence` terlihat (`True`).
- `#operator-summary`: `Gateway: 9router (http://localhost:20128/v1) · Inferensi Eksternal: NONAKTIF · Izin Berbayar: TIDAK · Fallback: deterministic · API Key: KOSONG`.
- `#learning-summary`: `Provider: offline-rule-council-v2 · LLM Lokal: BLOCKED · Integritas Memori: TERVERIFIKASI · 2 episode · 2 entri Museum of Failures · Knowledge Graph: 7 simpul, 8 sisi · 2 siklus council · Engine Gate: CLOSED_UNTIL_2026_12_10_10_08_15_WIB`.

## 4. Rencana Pemulihan Data Historis XAU/USD (Mission 07B)

Dataset privat XAU/USD sebelumnya tidak ada di laptop Windows lokal ini. Rencana pemulihan tanpa melewati gate Mission 07B:
1. Unduh ulang secara interaktif dari sumber resmi HistData (`Generic ASCII → Tick Data Quotes → XAUUSD → 2026 → November → HISTDATA_COM_ASCII_XAUUSD_T_202611.zip`) ke direktori privat di luar repo.
2. Verifikasi SHA-256 ZIP asal (`34cfc9f2412e88ba345692077e952b4c34f17a011af0eb7b2fbac34165ec075f`) dan CSV asal (`cfe21e5e20070d99d611d55db87a581a0747ee1b1273601676484f86c1d7f758`).
3. Jalankan normalisasi lokal agar menghasilkan SHA-256 terverifikasi (`b0c40818a9267369172fca452197aca1fe0f0fc1b69dd5d59ea7c18bdfee4d72`, 32.375 baris) lalu lakukan tinjauan & persetujuan manusia pada [MISSION_07B_DATASET_REVIEW_DRAFT.json](../v6/MISSION_07B_DATASET_REVIEW_DRAFT.json).
4. **Gate Native RC10:** Tetap tertutup hingga **10 Desember 2026, 10:08:15.108030 WIB**.

## 5. Verifikasi Pengujian

- **Suite Penuh (`python -m unittest discover -s tests -q`):** **141 tes** — **127 passed**, **0 failed**, **14 skipped**.
- **Suite Mission 08–12 (`AQ_REQUIRE_INTELLIGENCE=1`, `AQ_REQUIRE_BROWSER=1`):** **25/25 passed** (termasuk [test_v6_mission12.py](../../tests/test_v6_mission12.py)).
