# AZWORXQUANT — Laporan Implementasi Phase 02G

Tanggal: 7 Desember 2026. **Putusan: NOT READY untuk penerimaan G02; bukti engineering siap diaudit dalam scope terbatas.**

## Ringkasan
Tiga temuan keamanan konkret telah diperbaiki dan diuji. Kesembilan wheel yang dipin telah diverifikasi terhadap PyPI, metadata lisensi, serta attestation publisher. OSV tidak mengembalikan temuan untuk kedua versi paket. Semua matrix regresi lulus. Adopsi dependency masih berupa proposal, bukan persetujuan independen. Akuisisi Binance Vision tidak dilakukan karena persetujuan owner atas terms dan kelayakan lingkungan belum dikonfirmasi.

## Identitas dan bukti
- Baseline: 320c468d91d2dda0a07258bd90703b8266a9cfc7; implementasi 02F: 99e4c60a34a0a9cb9676e9d3fdae7a9b9758f4ef.
- Implementasi 02G: [aa80350222052fa59835bcd6bb2eb205d1680de1](https://github.com/muhammadfahrulazwar/azworxquant/commit/aa80350222052fa59835bcd6bb2eb205d1680de1).
- Dokumentasi, bukti audit dan SBOM: [5384eb97ad5448b51afe1dc105a81821b85a6fae](https://github.com/muhammadfahrulazwar/azworxquant/commit/5384eb97ad5448b51afe1dc105a81821b85a6fae).
- [CI 47784450332](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47784450332), [security job 146511058324](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/47784450332/job/146511058324).
- [Draft PR #1](https://github.com/muhammadfahrulazwar/azworxquant/pull/1), target develop; [branch](https://github.com/muhammadfahrulazwar/azworxquant/tree/feature/phase-02-market-data).
- Commit laporan terpisah; SHA-nya dirujuk melalui URL publikasi, tidak disisipkan ke isi commit sendiri.

## Temuan dan perbaikan
1. License metadata: mismatch expression, legacy license dan classifier ditolak, bukti kosong ditolak. MIT classifier eksplisit diterima; BSD classifier generik saja tidak membuktikan BSD-3-Clause.
2. Seluruh hash lock: parser pin per paket, exact coverage CPython 3.12/3.13 Linux x86-64 dan Windows AMD64, ditambah universal websockets. File yanked, platform tak dikenal, digest salah, metadata identitas salah ditolak. Download wheel dibatasi dan hash diverifikasi ulang. Bukan hanya Linux 3.13.
3. OSV: hanya object kosong atau field vulns yang diterima; error payload, pagination tak ditangani, tipe salah dan finding malformed ditolak. Kegagalan jaringan tidak dianggap nol temuan.
4. Attestation: pypi-attestations 0.0.30, top-level wheel verifier hash-pinned, venv audit terisolasi, publisher repository dibatasi. Semua sembilan verifikasi berhasil. Tidak ada verifier di runtime riset.

## Security evidence
Scanner direct-osv-audit/2, database https://api.osv.dev/v1/query, waktu 2026-12-07T08:53:15.494782Z. DuckDB 1.4.4 (MIT) dan websockets 16.0 (BSD-3-Clause): masing-masing nol temuan OSV. Sembilan wheel hash dan attestations berhasil diverifikasi; publisher DuckDB duckdb/duckdb-python dan websockets python-websockets/websockets.
Bukti lengkap dengan hash/nama setiap wheel: [audit evidence JSON](https://github.com/muhammadfahrulazwar/azworxquant/blob/5384eb97ad5448b51afe1dc105a81821b85a6fae/docs/licenses/phase02g-audit-evidence.json). SBOM CycloneDX 1.5 sembilan artefak: [SBOM](https://github.com/muhammadfahrulazwar/azworxquant/blob/5384eb97ad5448b51afe1dc105a81821b85a6fae/docs/licenses/phase02-sbom.json).
Residual risk: audit native binary, embedded libraries, reproducible build dan source review penuh belum dilakukan. Attestation bukan sertifikasi keselamatan kode. OSV tidak menjamin tidak ada kerentanan. Dependency transitif verifier audit belum hash-locked/audited; verifier diisolasi dari runtime dan checkout security tidak menyimpan credentials. CI memperingatkan deprecation Node 20 pada actions checkout/setup-python. Tidak mengubah versi kandidat. Tidak mengklaim formal security certification.
[ADR 0006](https://github.com/muhammadfahrulazwar/azworxquant/blob/5384eb97ad5448b51afe1dc105a81821b85a6fae/docs/adr/0006-limited-dependency-adoption.md): PROPOSED, bukan APPROVED. Rekomendasi hanya DuckDB pin untuk riset privat nonkomersial terisolasi, extension autoload/autoinstall disabled, no secrets. Websockets hanya fixture legacy.

## Regresi
Run 47784450332: 9/9 jobs completed success; 74 tes unik, 592 eksekusi, 580 lulus, 12 skip, 0 gagal. Empat offline masing-masing 71 lulus + 3 skip dependency (dua DuckDB dan satu websockets); empat candidate masing-masing 74 lulus, 0 skip. Enam tes baru untuk validasi OSV, license dan hash coverage; tidak mengulang pekerjaan recovery yang telah lulus. Log tiap matrix diperiksa.
| Platform | Offline job | Candidate job |
|---|---:|---:|
| Ubuntu 3.12 | 146511057902 | 146511058445 |
| Ubuntu 3.13 | 146511058381 | 146511058553 |
| Windows 3.12 | 146511058275 | 146511058393 |
| Windows 3.13 | 146511058207 | 146511058198 |
Tidak ada local regression baru; CI adalah bukti remote pada SHA implementasi, bukan klaim PR merge-ref atau report-only commit.

## Data nyata dan replay
0 candle nyata, 0 ZIP resmi, coverage aktual kosong, checksum resmi belum diperoleh, manifest ID nyata belum tersedia, replay/economic hash nyata belum tersedia. Januari 2025 target 744 jam; tahun 2025 target 8760 jam, bukan hasil. Fixture E2E 02F tetap teruji pada regresi 02G; tidak dianggap bukti venue live. Tidak mengakses dataset dan tidak menerima terms atas nama owner. Tidak ada raw dataset di GitHub atau layanan lain.

## Owner authorization dan perintah
Owner wajib membaca [Vision Dataset Terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md) dan [Binance Terms of Use](https://www.binance.com/en/about-legal/terms), mengonfirmasi secara eksplisit penerimaan pribadi serta kelayakan dirinya dan mesin akses (negara dan lingkungan yang sah tanpa VPN/proxy/bypass). Mandat engineering tidak sama dengan konfirmasi ini. Management wajib menyetujui ADR 0006 setelah mempertimbangkan residual risk. Jangan isi guardrail approval sebelum benar-benar disetujui. Jika terms berubah, hentikan dan review ulang.
Setelah kedua approval nyata diperoleh, pada checkout branch yang diverifikasi di mesin Windows privat yang eligible, jalankan PowerShell dari root repository:
```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: --no-deps --require-hashes -r requirements-phase02-candidate.txt
$env:AQ_MODE = 'paper'
$env:AQ_ARCHIVE_PURPOSE = 'private-noncommercial-historical-research'
# Hanya setelah owner benar-benar memeriksa blob terms ini dan menerima terms:
$env:AQ_ARCHIVE_ACCESS_REVIEW = 'd47bf55acfd83456d6fe57b31f400b42bda83c19'
# Hanya setelah management benar-benar memberi approval independen:
$env:AQ_ARCHIVE_SECURITY_REVIEW = 'approved'
$root = Join-Path $env:LOCALAPPDATA 'AzworxQuant\binance-2025'
.\.venv\Scripts\python.exe -m azworxquant.market_data.archive_run --year 2025 --month 1 --root $root
# Hanya jika Januari lulus seluruh validasi:
.\.venv\Scripts\python.exe -m azworxquant.market_data.archive_run --year 2025 --root $root
```
Folder harus berada di luar checkout, privat, tidak tersinkron ke layanan eksternal. Hentikan jika akses ditolak. Simpan checksum/manifest/replay output sebagai evidence privat. CLI reuse checkpoint Januari dan memvalidasi ulang receipt. Tidak perlu perubahan arsitektur.

## File dan keputusan
Modifikasi tools/audit_dependencies.py, .github/workflows/ci.yml; baru tests/test_dependency_audit.py. Dokumentasi PROJECT_STATE.md, TASKS.md, SECURITY.md, CHANGELOG.md, docs/licenses/phase02.md; SBOM diperbarui, audit evidence JSON dan ADR 0006 baru. Tidak ada file dihapus, provider tidak berubah, tidak menambah fitur trading. Keputusan engineering: verifier terisolasi, fail-closed atas pagination yang tidak diimplementasikan, package-level SBOM sembilan wheel, rekomendasi scope DuckDB saja. Tidak menyetujui sendiri ADR.

## Acceptance
| Gate | Status |
|---|---|
| G02-A tiga temuan konkret | PASS |
| G02-A regression, OSV, wheel, license, attestation | PASS |
| G02-A engineering evidence scope terbatas | PASS teknis |
| G02-A independent adoption | BLOCKED |
| G02-B owner acceptance/eligible environment | BLOCKED |
| G02-B real data, checksums, manifest, replay | BLOCKED |
| G02 keseluruhan | BLOCKED |

**NOT READY** untuk penerimaan Phase 02; tidak ada merge, deployment, Phase 03, live trading atau reaktivasi integrasi deferred. Hentikan pekerjaan engineering setelah batch ini; yang diperlukan adalah keputusan owner dan management serta akuisisi terotorisasi, bukan redesign.
