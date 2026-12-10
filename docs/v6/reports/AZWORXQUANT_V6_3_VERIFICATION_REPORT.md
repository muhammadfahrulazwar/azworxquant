# V6.3 — Verification report (snapshot 10 Desember 2026)

## Hosted Foundation CI (push, attempt 1)

| SHA kode | Run | Sukses / total | Gagal | Belum selesai |
|---|---|---:|---:|---:|
| 7b51f2e | [48561876347](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48561876347) | 16/17 | 1 | 0 |
| 823bab5 | [48563745469](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48563745469) | 17/17 | 0 | 0 |
| 1460351 | [48564345669](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48564345669) | 15/17 | 0 | 2 |
| e6b4980 | [48565149884](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48565149884) | 13/17 | 0 | 4 |
| 2f3d173 | [48565786158](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48565786158) | 8/17 | 0 | 9 |

Status adalah snapshot sebelum commit laporan; cek kembali API dan job final SHA. Run 48563745469 completed/success. Tidak ada klaim CI final hijau. Existing CI: 4 core, 4 candidate-fixtures, 4 intelligence, 4 browser, 1 dependency-security. Command utama `python -m tools.run_ci_tests` memakai discovery dan menyimpan sanitized outcomes; browser menetapkan AQ_REQUIRE_TERMINAL/ANALYTICS/INTELLIGENCE/CANDIDATES/BROWSER=1, Edge Windows/Chromium Linux, hash-lock dan privacy guard. Tidak ada perubahan workflow atau lock dalam misi ini. Workflow native terpisah tidak diaktifkan.

### Bukti log yang dibaca

- [149206114927](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48561876347/job/149206114927): Windows 3.12, 483 tes, 469 lulus, 13 skip, 1 error, 626.989 s, exit 1. Mission 22 BrowserTests: `Reuse verified source session` mengharapkan 2 option, aktual 1 setelah 5 s; cleanup Windows juga muncul pada traceback. Akar penyebab belum dikonfirmasi; tidak mengubah expected value/timeout. Pada commit URL seluruh 17 job lulus; tidak membuktikan akar masalah telah diperbaiki.
- [149212734053](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48563745469/job/149212734053): Linux core 3.13, 469 tes, 341 lulus, 128 skip, 0 gagal, 75.820 s; 3 manifest dan 3 URL tes `ok`.
- [149214897874](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48564345669/job/149214897874): Linux core 3.13, 476 tes, 347 lulus, 129 skip, 0 gagal, 75.534 s; enam storage tes `ok`; mounted route skip karena profil core.
- [149214898002](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48564345669/job/149214898002): Linux browser 3.13, 493 tes, 477 lulus, 16 skip, 0 gagal, 350.730 s. Test `test_settings_write_failure_preserves_disk_and_session_secrets` dan `test_mount_applies_persisted_limits_and_settings_save_preserves_risk` lulus; enam storage tes lulus.
- [149217769688](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48565149884/job/149217769688): Linux core 3.13, 479 tes, 350 lulus, 129 skip, 0 gagal, 61.723 s; tiga evidence reader, enam storage, tiga URL dan tiga manifest tes lulus. Skip mencakup dependensi opsional; seluruh daftar skip belum diaudit.

## Local evidence (CPython 3.13.5 Linux)

| Harness | Command | Baseline | Setelah perubahan |
|---|---|---|---|
| Manifest | unittest normal dan -O (sesi sebelumnya) | 1/3 lulus | 3/3 lulus masing-masing |
| URL | PYTHONPATH=baseline atau corrected python -m unittest discover -s tests -v | 3 metode; 10 subtest gagal; exit 1 | 3/3; exit 0 |
| Storage | PYTHONPATH=baseline atau corrected python -m unittest discover -s tests -v | Adapter baseline ilustratif, bukan checkout; exit 1 | 6/6; exit 0, 60 update paralel |
| Reader | PYTHONPATH=isolated python -m unittest discover -s tests -v | Perilaku fungsi lama dipertahankan | 3/3; exit 0; checksum/GENERATOR asli diekstrak |
| Engine | python prefix_check.py | Jalur salah mencapai sentinel | 3 pemeriksaan/3 lulus; exit 0; hanya dispatch prefix |

Full local checkout, clean wheel, Pyrefly terpin, stress lintas proses dan restart, digest sejarah lengkap, audit seluruh skip, final browser/PR CI, benchmark kapasitas dan independent reviewer: NOT_RUN atau belum selesai. Tidak melakukan historical admission, inference, maupun deployment. Acceptance: PARTIAL/BLOCKED.

## Continuation 02 — pembaruan 10 Desember 2026

Lihat [Continuation 02](AZWORXQUANT_V6_3_CONTINUATION_02_REPORT.md) untuk tabel CI per SHA, error import yang direproduksi, perbaikan 1105874 (17/17), timeout Mission 21 Windows pada 388c556, dan tes core terbaru b114359. Snapshot di atas tetap catatan historis; penerimaan final masih terbuka.

## Continuation 03 — update

Lihat [Continuation 03](AZWORXQUANT_V6_3_CONTINUATION_03_REPORT.md) untuk konfirmasi 17/17 b114359, kegagalan docs-only f798fe1, strict JSON 17/17 pada 4e1b269, clean-wheel terpin tiga profil dan snapshot seluruh run per SHA. Status final masih terbuka; tidak menghapus catatan sebelumnya.

## Continuation 05 — recovery and regression matrix

[Continuation 05](AZWORXQUANT_V6_3_CONTINUATION_05_REPORT.md) records actual completed C04 runs (17/17, 12/17, 12/17, 9/17, 8/17), restored Intelligence 4/4 on f330725 and c444d58, deterministic P10 regression, Candidate log unavailable and later success, Windows lifecycle findings, Chromium dependency setup failure. Current browser matrix remains open. Historical snapshots retained. [D07](AZWORXQUANT_V6_3_D07_SETTINGS_CONTRACT.md) is pending, not a test waiver.

## Continuation 06 — approved D07

Option A approved before implementation; D01–D06 unchanged. [Approved decision](AZWORXQUANT_V6_3_D07_APPROVED_DECISION.md), [C06 report](AZWORXQUANT_V6_3_CONTINUATION_06_REPORT.md). P10/11.5 unchanged, P10 4/4 profiles passed on 79134b7; 79b0be8 completed 17/17; dd42f37 17/17 PASS, 0 FAIL, 0 pending. Startup read-only recovery and explicit repair implemented, continuous external-edit quarantine not verified. PARTIAL / BLOCKED — NOT ACCEPTED.
