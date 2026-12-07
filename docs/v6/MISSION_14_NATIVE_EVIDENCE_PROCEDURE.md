# Prosedur evidence native RC10 dan perintah pilot

Belum dijalankan. Setiap langkah yang memasang perangkat lunak memerlukan persetujuan owner. Pin `docs/v6/NATIVE_ADMISSION_PIN.json` tidak boleh dibuat sebelum evidence ditinjau manusia.

## Lingkungan yang direkomendasikan
Wheel RC10 yang dipin adalah CPython 3.13 Linux x86-64 (glibc 2.34+). Laptop owner memakai Windows 11 Home, sehingga wheel itu tidak dapat dipasang di Windows.

Hasil pemeriksaan (tanpa memasang apa pun):
- WSL2 tersedia (versi default 2), virtualisasi firmware aktif, ruang disk C: sekitar 209 GB.
- Satu-satunya distro adalah `docker-desktop` (berhenti). Itu distro internal Docker, bukan lingkungan Python yang layak. Daemon Docker tidak berjalan.
- Python Windows ada (3.13, 3.14, 3.15) tetapi tidak berguna untuk wheel Linux.

Rekomendasi: pasang Ubuntu 24.04 di WSL2 (glibc 2.39), lalu venv CPython 3.13 untuk RC10, dan venv terpisah untuk Chronos. Data privat tetap di `%LOCALAPPDATA%` dan dibaca dari WSL melalui `/mnt/c/...` (di luar repo). Runner GitHub tidak cocok untuk replay karena data tidak boleh meninggalkan laptop; runner hanya cocok untuk workflow build `v6-native-review`.

## Langkah evidence (setelah 10 Des 2026 10:08:15.108030 WIB dan persetujuan owner)
1. Di WSL Ubuntu: `python3.13 -m venv ~/aq-rc10` lalu pasang dengan `--require-hashes -r requirements-v6-rc10.txt`. Jalankan `pip check`.
2. Hasilkan paritas V1 dan RC10 dari dua venv terpisah: `python -m tools.v6_compare_rc10 --collect v1 > parity-v1.json` dan `--collect rc10 > parity-rc10.json` (masing-masing dengan interpreternya).
3. Siapkan SBOM dan laporan keamanan (`osv_findings`, `unresolved_licenses`) dari `tools/v6_native_validation.py` / workflow `v6-native-review`, ditinjau manusia.
4. Di venv RC10: `python -m tools.native_evidence --wheel <whl> --upstream-rev <40-hex> --sbom ... --security-report ... --parity-v1 ... --parity-rc10 ... --reviewed-by "<nama>" --reviewed-at <UTC> --output evidence.json`. Alat ini memeriksa hash wheel terhadap pin di `requirements-v6-rc10.txt`, tag WHEEL terhadap host, RECORD, hash binary native, dan paritas. Alat ini tidak membuat pin.
5. Manusia meninjau `evidence.json`, lalu commit `docs/v6/NATIVE_ADMISSION_PIN.json` berisi `{"evidence_sha256": "<hash>"}` melalui review.

## Perintah pilot tunggal (setelah ketiga gate PASS)
```
python -m tools.mission14_pilot run --approval <signed.json> --native-evidence evidence.json \
  --workdir <di-luar-repo> --instrument-spec-ref <ref> --rc10-python <py> --ai-python <py> \
  --chronos-src <dir> --chronos-model <dir>
```
`--native-evidence` wajib. Perintah menolak jalan bila persetujuan owner, batas waktu, atau evidence native belum PASS.

## Ketersediaan Chronos-Bolt (diperiksa lokal)
Tidak ada checkout kode Chronos, tidak ada bobot model (`config.json`, `model.safetensors`), dan Python Windows tidak memiliki `torch` maupun `safetensors`. Revisi yang dipin: kode `e92ce1f306e69c4a2f734057178dc33b7d11e218`, model `a0e552de83495b5c28c14c71c374f3e33280b340`, Torch `2.15.0+cpu`. Semuanya harus diunduh setelah persetujuan owner.
