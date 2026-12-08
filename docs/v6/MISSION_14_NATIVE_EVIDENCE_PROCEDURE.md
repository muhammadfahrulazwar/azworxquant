# Prosedur evidence native RC10 dan perintah pilot

RC10 belum dibangun. Pin `docs/v6/NATIVE_ADMISSION_PIN.json` tidak boleh dibuat sebelum evidence ditinjau manusia.

## Dua wheel yang berbeda
| Wheel | Asal | Peran |
| --- | --- | --- |
| Referensi | PyPI `nautilus_trader==2.0.0rc10`, hash `95a69f10…` di `requirements-v6-rc10.txt` | Dipakai pekerjaan fixture awal. Dicatat sebagai `reference_wheel_sha256`. **Tidak pernah diadmisi.** |
| Teraudit | Dibangun ulang oleh workflow `v6-native-review` (maturin, `Cargo.lock` terkunci, patch `serde_json 1.0.157`) dari revisi `09d9233f940a52eeba235063367dc3338cd15313`, hanya setelah 10 Des 2026 10:08:15.108030 WIB | Satu-satunya artefak yang boleh terikat pada evidence. |

Evidence mengikat: hash wheel teraudit (harus tercatat di `wheel-sha256.txt` artefak build dan berbeda dari wheel referensi), revisi sumber, hash patch dan `Cargo.lock`, hash SBOM, temuan OSV, hash RECORD terpasang, tag WHEEL terhadap host, dan hash setiap binary native terpasang yang harus sama dengan anggota wheel teraudit (`wheel_member_sha256`). `admission.py` menolak evidence tanpa `build_kind = audited-rebuild` atau bila hash wheel sama dengan referensi.

### Cakupan paritas dan ikatan paket terpasang
- **Paritas hanya S0 dan S1.** V1 hanya dapat menjalankan S0 dan S1, sehingga tujuh skenario 	ools/v6_compare_rc10.py (control/S0, ound_trip/S1, kill_switch/S1, wide_spread/S1, expired/S1, gap_stop/S1, duplicate_time/S0) adalah satu-satunya paritas yang mungkin. S2 tetap riset-saja di RC10 dan evidence mencatat s2_parity = not-covered-research-only. Evidence yang mengklaim S2, kekurangan skenario, atau punya hash per skenario yang berbeda ditolak. Hasil S2 dari pilot tidak boleh dilaporkan sebagai terverifikasi paritas.
- **Isi paket terpasang = isi wheel teraudit.** content_manifest_sha256 adalah digest atas setiap berkas wheel (kecuali INSTALLER, REQUESTED, direct_url.json, RECORD yang ditulis pip). dmission.py menghitung ulang digest itu dari RECORD terpasang dan hash berkas di disk saat dijalankan; binary native harus sama dengan anggota wheel.
- **Provenansi build:** 14 berkas artefak workflow (source.txt, source.patch, Cargo.lock, ustc.txt, maturin.txt, 
ative-elf.txt, dst.) di-hash, ditambah --workflow-run-id dan --workflow-commit (commit repo 40-hex yang menjalankan workflow). Pemeriksa manusia mencocokkannya dengan halaman run GitHub; tidak dapat diverifikasi offline.

## Lingkungan (sudah disiapkan, Windows tetap OS utama)
Ubuntu 24.04.5 LTS di WSL2 (distro `Ubuntu-24.04`, pengguna non-root `aq`, glibc 2.39, x86-64). Distro default WSL tidak diubah. CPython 3.13.18 dari python-build-standalone rilis `20261201` (tarball sha256 `74476ed07c13f985dec8d55715c71154c1b2e88c9bcd0ef3c3ed39e8e14fef0c`, cocok dengan `SHA256SUMS` rilis). Venv di `~/aq`: `venv-rc10` (kosong sampai wheel teraudit ada), `venv-v1` (kosong), `venv-chronos` (terpasang). Repo ditaruh di `~/aq/repo` lewat `git archive`, bukan lewat konfigurasi git.

## Langkah evidence (setelah deadline dan persetujuan owner)
1. Jalankan workflow `v6-native-review` (`workflow_dispatch`), unduh artefak `v6-native-candidate-evidence`.
2. Di WSL: pasang wheel teraudit ke `venv-rc10` dengan `pip install --no-index --no-deps <wheel>`, `pip check`. Pasang V1 di `venv-v1` dari `requirements-v6-engine-candidate.txt`.
3. `python -m tools.v6_compare_rc10 --collect v1 > parity-v1.json` (interpreter V1) dan `--collect rc10 > parity-rc10.json` (interpreter RC10).
4. Di venv RC10: `python -m tools.native_evidence --build-evidence-dir <artefak> --wheel <artefak>/wheels/<wheel> --parity-v1 parity-v1.json --parity-rc10 parity-rc10.json --reviewed-by "<nama>" --reviewed-at <UTC> --workflow-run-id <id> --workflow-commit <sha40> --output evidence.json`. Alat tidak membuat pin.
5. Manusia meninjau `evidence.json`, lalu commit `docs/v6/NATIVE_ADMISSION_PIN.json` berisi `{"evidence_sha256": "<hash>"}` melalui review.

## Perintah pilot tunggal (setelah ketiga gate PASS), dijalankan di WSL
```
cd ~/aq/repo
AQ_MODE=paper PYTHONPATH=. python -m tools.mission14_pilot run \
  --approval <signed.json> --native-evidence evidence.json \
  --normalized-dir /mnt/c/Users/HP/AppData/Local/AzworxQuant/private_histdata/202611_normalized_with_status \
  --workdir <di-luar-repo> --instrument-spec-ref <ref> \
  --rc10-python ~/aq/venv-rc10/bin/python --ai-python ~/aq/venv-chronos/bin/python \
  --chronos-src ~/aq/src/chronos-forecasting/src --chronos-model ~/aq/chronos-model
```
`--native-evidence` wajib. Perintah menolak jalan bila persetujuan owner, batas waktu, atau evidence native belum PASS.

Pilot meneruskan ssumptions.json ke zworxquant.v6.historical dengan settlement = native-exact, kuantitas 1, step 1, komisi 0,25. Tanpa itu, default exact-cent menolak harga 6 desimal. Batas risiko (max_notional, max_spread, max_loss, max_drawdown, max_trade_risk) tidak disentuh.

## Chronos-Bolt Tiny (terpasang dan terverifikasi)
- Kode: `amazon-science/chronos-forecasting` di commit `e92ce1f306e69c4a2f734057178dc33b7d11e218` (HEAD terverifikasi, tree bersih).
- Model `amazon/chronos-bolt-tiny` revisi `a0e552de83495b5c28c14c71c374f3e33280b340`: `config.json` `278f0086…85e0` dan `model.safetensors` `75068728…30a32` cocok dengan konstanta di `prediction.py`.
- Dependensi: 45 wheel PyPI ditambah `torch 2.15.0+cpu` dari indeks CPU PyTorch. Setiap digest dibandingkan dengan digest yang dipublikasikan indeks saat unduh. Kunci hash ada di `requirements-v6-prediction.lock.txt`. Satu wheel `psutil` free-threaded (`cp313t`) sempat terpilih salah dan sudah diganti dengan wheel `abi3` yang benar sebelum pemasangan.
- `pip check` bersih; `torch 2.15.0+cpu`, `transformers 5.26.0`, `safetensors 0.8.0`.
