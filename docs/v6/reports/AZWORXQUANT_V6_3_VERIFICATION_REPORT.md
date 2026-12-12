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


## C08–10 current snapshot

# Continuation 10 — candidate freeze and verification

Implementation freeze b678ebe70fb8fb971899ace78c789f47e9658a4d. Snapshot 6/17 PASS, 0 FAIL, 11 pending. Existing Foundation workflow only, no rerun invented.

| SHA | Run | PASS | FAIL | Pending |
|---|---|---:|---:|---:|
| 6e78b9f | [48650556573](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48650556573) | 17 | 0 | 0 |
| 8526987 | [48652764596](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48652764596) | 17 | 0 | 0 |
| ad56b9c | [48695746673](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48695746673) | 16 | 0 | 1 |
| 83e301e | [48696033001](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696033001) | 14 | 0 | 3 |
| 307ba82 | [48696203431](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696203431) | 11 | 2 | 4 |
| b678ebe | [48696393397](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397) | 6 | 0 | 11 |

| Profile | Job | Status |
|---|---|---|
| dependency-security | [149684548523](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684548523) | success |
| browser-verification (ubuntu-latest, 3.13) | [149684548639](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684548639) | in_progress |
| offline-core (3.12, windows-latest) | [149684548808](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684548808) | in_progress |
| browser-verification (windows-latest, 3.13) | [149684548826](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684548826) | in_progress |
| browser-verification (windows-latest, 3.12) | [149684548846](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684548846) | in_progress |
| intelligence (3.12, windows-latest) | [149684548849](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684548849) | success |
| browser-verification (ubuntu-latest, 3.12) | [149684548868](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684548868) | in_progress |
| offline-core (3.13, windows-latest) | [149684548884](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684548884) | in_progress |
| candidate-fixtures (3.13, windows-latest) | [149684548914](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684548914) | in_progress |
| intelligence (3.13, ubuntu-latest) | [149684548935](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684548935) | success |
| intelligence (3.13, windows-latest) | [149684548955](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684548955) | success |
| candidate-fixtures (3.12, windows-latest) | [149684548975](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684548975) | in_progress |
| intelligence (3.12, ubuntu-latest) | [149684548982](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684548982) | success |
| offline-core (3.12, ubuntu-latest) | [149684548988](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684548988) | in_progress |
| candidate-fixtures (3.12, ubuntu-latest) | [149684549028](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684549028) | success |
| offline-core (3.13, ubuntu-latest) | [149684549042](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684549042) | in_progress |
| candidate-fixtures (3.13, ubuntu-latest) | [149684549079](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48696393397/job/149684549079) | in_progress |

Final profile commands: python -m tools.run_ci_tests (offline/candidate/browser); intelligence uses workflow explicit unittest list; offline-core python tools/verify_core_wheel.py --download-build-tool --verify-terminal; dependency-security existing hash/attestation and advisory steps. Profiles Python 3.12/3.13 Linux and Windows, actual patch versions from runner logs not fully collected. C07 17/17 verified; final candidate 6/17 PASS, 0 FAIL, 11 pending. Final skip inventory/type checking/full historical receipts incomplete. Do not treat pending jobs as pass. No merge/deploy/publish.

Verdict PARTIAL / BLOCKED — NOT READY FOR INDEPENDENT REVIEW. Full acceptance NOT ACCEPTED.


## C10 correction — latest candidate

Candidate test/verification SHA: `ac29e90f9a7619fd7053cf285d9342855015049d`; runtime code remains at b678ebe70fb8fb971899ace78c789f47e9658a4d. Five implementation/verification commits plus two documentation commits for C08–10 (documentation HEAD recorded externally). Prior reports above are snapshots. Windows extended installed lifespan probe failed on 307ba82 (jobs 149683884242 and 149683884518) and b678ebe (149684548808 and 149684548884). Child stderr was captured and not exposed; root cause not established. ac29e90 moves the offline audit hook after asyncio loop setup but before application construction/lifespan; explicitly checks hook rejection of socket.connect and adds fixed sanitized failure categories. Hypothesis: Windows loop bootstrap uses an internal socketpair. This is a test harness change only, not weakening application authorization. No timeout increase, no disabled test or blind retry. [Correction CI 48697153113](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48697153113): 0/17 PASS, 0 FAIL, 17 pending at this documentation snapshot. Extended installed verification not accepted until actual successful logs. Verdict C: PARTIAL / BLOCKED — NOT READY FOR INDEPENDENT REVIEW; full acceptance NOT ACCEPTED. No merge, deployment or admission.


## Final closure reconciliation — 11 December 2026

Historical sections above remain snapshots. Current verified offline scope is pinned to `a1a22375ac23c31bce88ed04edd117bb291c9cbe`: [Foundation CI 48697322301](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48697322301), push attempt 1, completed 17/17 PASS. The previous [candidate run 48697153113](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48697153113) at `ac29e90f9a7619fd7053cf285d9342855015049d` remains 16/17 PASS, one failure (Mission 27, Windows 3.13); no pending jobs. The intervening commit changed documentation only. All four installed probes passed on the verified HEAD. Full acceptance remains NOT ACCEPTED; no independent approval is asserted. **Verdict B: PARTIAL / BLOCKED — READY FOR INDEPENDENT REVIEW OF VERIFIED SCOPE.** Review is limited to pinned offline/synthetic evidence and is not release authorization. See [final verification addendum](AZWORXQUANT_V6_3_FINAL_VERIFICATION_ADDENDUM.md) for evidence, exclusions and outstanding risks.

Both final runs have all 17 job logs inspected; 1,240 unittest skip occurrences per run, with 58 browser skips per run. Four Offline Core probes report installed synthetic resources, protected resource rejection, offline lifespan and ownership release. Dependency Security passed; HEAD log records nine wheel attestations and OSV finding_count=0. See addendum for profile and job inventory. This is not full installed worker verification or complete security certification.


## Final independent audit micro-patch — 11 December 2026

Implementation `cf026e52e7e7a34dbc46cdf8ca3d67214d1bc813`; [Foundation CI 48708425621](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48708425621): 16/17 PASS, 0 FAIL, 1 unfinished at documentation snapshot. MP-01 adds pending/failed-stop settings guard, preserves protective credential revocation; cross-reference V62-02 and CR-02, both still partial. MP-02 corrects sanitized Mission 27 response diagnostics; historical root cause remains unresolved. Original 29 dispositions unchanged (4 satisfied core/code/process, 18 partial, 5 blocked, 2 deferred, 0 not started, 0 fully accepted). See [focused micro-patch report](AZWORXQUANT_V6_3_FINAL_MICROPATCH_REPORT.md). Previous findings, historical failed CI, D01-D06 and approved D07 remain binding. Full acceptance NOT ACCEPTED.

Preserve earlier snapshots. New test evidence and per-profile job IDs are in the linked report.


## Completed corrected implementation CI — 11 December 2026

Supersedes only the preceding unfinished CI snapshot. Foundation CI [48708425621](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48708425621), push attempt 1 at `cf026e52e7e7a34dbc46cdf8ca3d67214d1bc813`, completed **17/17 PASS, 0 FAIL, 0 pending**. Final Windows 3.13 browser [149725360843](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48708425621/job/149725360843): 564 tests in 657.744s, OK (skipped=13). All three emergency-stop tests, both diagnostic tests, original Mission 27 deadline/cancellation test, authentication/origin/redaction and D07 recovery test report ok across all four browser profiles. Four installed probes and Dependency Security passed. Total main unittest suite occurrences: 7,020 (5,780 passed, 1,240 skipped, 0 failures/errors); browser skip occurrences 58, native/RC10, Chronos, workbook, optional engine and Linux-only platform exclusions as previously classified. Preliminary parity/equivalence suites are separate. MP-01 local guard and MP-02 diagnostic correction verified within offline scope; historical Mission 27 HTTP status/application cause remains unknown, no full cross-process or cross-subsystem acceptance. Qualified independent-audit closure supported for corrected offline scope; original 29 dispositions unchanged, full V6.3 NOT ACCEPTED. No fresh independent approval, release, merge, deployment or admission. The subsequent documentation-only CI has separate status.
