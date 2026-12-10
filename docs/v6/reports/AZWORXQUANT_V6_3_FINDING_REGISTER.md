# V6.3 — Register seluruh 29 finding

SHA audit awal: `ce1e6133a59784f3b29db4c32fda85311e641840` (Master Mission). SHA kerja terakhir: `c444d585440c53d3068962c6997567eeb93f4d1c`. Prioritas mengikuti Master Mission. Status implementasi berbeda dari disposisi acceptance. `UNVERIFIED` tidak berarti bug terbukti, sedangkan `BLOCKED` berarti ada batas keputusan spesifik. Referensi kode awal adalah lokasi dari Master Mission kecuali disebut diperiksa ulang. Commit pendek di bawah dapat diakses melalui https://github.com/muhammadfahrulazwar/azworxquant/commit/ dan SHA lengkap di laporan implementasi.

| ID | Prioritas | Implementasi | Acceptance | Bukti/kontrak dan perubahan | Risiko residual / tindakan review |
|---|---|---|---|---|---|
| 1.1 | P0 | Ditahan | BLOCKED | Master: runtime/backtest/lab memiliki semantik berbeda; tidak diubah | D01: keputusan kontrak dan versi, oracle independen |
| 1.2 | P0 | Implemented 6408b5a | UNVERIFIED | init=False; constructor/asdict and historical digest; no new parameter | Constructor input interpretation and final verification open |
| 1.3 | P0 | Implemented 7b51f2e | UNVERIFIED | Explicit ValueError; normal/-O regression lulus di CI terdahulu; b114359 17/17 | Final SHA dan digest receipt historis lengkap pending |
| 2.1 | P1 | Partial e6b4980, af1ef1f | UNVERIFIED | Internal analytical reader and read-only gate status, compatibility wrappers | Full installed Terminal and exhaustive runtime import scan pending |
| 2.2 | P1 | Partial d9969a6, 6a0d553 | UNVERIFIED | Core default config and static resources; 4 pinned wheel profiles previously passed | Checkout-dependent macro/strategy/fixture resources and installed Terminal open |
| 2.3 | P1 | Partial d9969a6, 6a0d553 | UNVERIFIED | 4/4 pinned core wheel, clean non-editable install, privacy and pip check | Installed Terminal and final acceptance NOT_RUN; no publication |
| 3.1 | P1 | Partial 66015f3, 1105874, 8d9a8fd, ddbf4ff, 7ca3c80 | UNVERIFIED | Spawn SQLite tests, fault-injection ownership cleanup Linux/Windows core | Mission21 observations/critique timeout not root-caused, full DB domains/workspace ownership open |
| 3.2 | P2 | Partial | UNVERIFIED | Helper settings memiliki annotations; verifier py_compile lulus | Pyrefly terpin NOT_RUN; baseline diagnostics/approval pin terbuka |
| 4.1 | P2 | Partial | DEFERRED_WITH_REASON | Ekstraksi helper settings dan evidence reader; tidak ada rewrite | Characterization/dependency map sebelum refaktor tambahan |
| 4.2 | P2 | Belum diubah | DEFERRED_WITH_REASON | Kontrak gateway/provider tidak disatukan | Peta auth, budget, redaksi dan mock dulu |
| 5.1 | P1 | Ditahan | BLOCKED | Master/ADR 0005: seleksi kumulatif tidak diubah | D02; jangan tuning atau klaim overfitting aktual |
| 5.2 | P1 | Belum diubah | UNVERIFIED | Konfigurasi simulasi tidak diubah | Inventaris versi dan hash tanpa perubahan semantik |
| 5.3 | P1 | Belum diubah | UNVERIFIED | Reader bukti sintetis dipindah, tidak ada benchmark baru | Benchmark kapasitas sintetis deterministik; data nyata tetap D03 |
| 6.1 | P3 | Partial ddbf4ff, 27e1877, f330725, c444d58 | UNVERIFIED | Import regression repaired 4/4 Intelligence on f330725 and c444d58; Mission20 bounded sanitized trace, 6/6 helper tests both modes | Windows startup/worker/UI root unknown; candidate 404; Chromium install failure; full mandatory verification pending |
| 6.2 | P3 | Partial | UNVERIFIED | 73/73 protected Git blobs identical through c444d58; prior skip/link audits | Full receipt SHA-256, final skip and links audit pending |
| V62-01 | P0 | Ditahan | BLOCKED | Master: biaya/jurnal penutupan virtual | D01; accounting tidak diubah |
| V62-02 | P0 | Partial 388c556, b114359 | UNVERIFIED | Reviewed 17/17 b114359, 5 runner generation/persistence/route tests PASS Windows/Linux browser | Direct engine lintas instance/process, approval/duplikasi dan final matrix belum lengkap |
| V62-03 | P0 | Ditahan | BLOCKED | Master: denominator exposure virtual | D01; tidak ubah cash/equity |
| V62-04 | P1 | Implemented 2f3d173 | UNVERIFIED | runtime direct dispatch menolak explicit native unsupported; terminal_jobs sudah menolak; prefix harness 3/3 | Full regression final SHA pending; auto tetap lama |
| V62-05 | P1 | Partial; strict-read regression 92ad1c2 | BLOCKED | Atomic RMW, strict writer preserved; all four mandatory P10 failures confirmed; local seven-fixture characterization | D07 decision on risk projection vs trusted operational startup; cross-process settings, unknown fields, durability and final route CI open |
| V62-06 | P1 | Belum diubah | UNVERIFIED | Master: populasi statistik dan sentinel | Definisi metrik, nullable UI dan fixture >50 belum diuji |
| V62-07 | P2 | Belum diubah | UNVERIFIED | Master: proposal/diagnostik | Reproduksi dampak dahulu, tidak ubah strategi |
| V62-08 | P1 | Belum diubah | UNVERIFIED | Master: saldo awal/settings duplikat | Tidak reset akun; D01 jika perubahan semantik |
| V62-09 | P2 | Belum diubah | UNVERIFIED | Master: health/security berbeda | Peta authorization/availability/readiness; jangan ubah boolean sembarang |
| CR-01 | P0 | Ditahan | BLOCKED | Master: jurnal penutupan darurat | D01; konsistensi virtual dan rollback harus diuji |
| CR-02 | P0 | Implemented lifecycle 388c556, b114359 | UNVERIFIED | Distinct stopping/termination; reviewed Windows/Linux browser lulus 5 runner tests | Stress lintas instance/process, final SHA dan accounting journal (D01) belum |
| CR-03 | P1 | Partial 7ca3c80 | UNVERIFIED | Jobs ownership fail-fast preserved; fault cleanup and two processes verified Linux/Windows core | Dedicated session_owner exclusive SQLite policy unchanged; app pre-lifespan writes and full workspace coverage open |
| CR-04 | Constraint | Partial 823bab5, 50a670e, 92ad1c2 | UNVERIFIED | Loopback syntax valid, strict writer and endpoint boundary; no authorization changes | D07 strict operational boundary must be retained; other connectors and final CI open |
| CR-05 | Constraint | Diterapkan pada laporan | UNVERIFIED | Recovery verified, 29-ID register and completed historical CI; D07 isolated | Mandatory final SHA, independent review and full acceptance open |

Tidak ada finding yang diberi acceptance penuh pada final SHA yang belum lulus seluruh matriks. Koreksi implementasi 1.2, 1.3, V62-04 dan CR-02 lifecycle; cakupan partial 2.1, 3.1, V62-02, V62-05 dan CR-04, plus dokumentasi/type/refactor terbatas. Rincian batch dan bukti: [Continuation 02](AZWORXQUANT_V6_3_CONTINUATION_02_REPORT.md). Status sumber audit lama bukan klaim reproduksi runtime.

Continuation 03: [laporan dan log](AZWORXQUANT_V6_3_CONTINUATION_03_REPORT.md). Bukti core wheel, lintas proses dan reviewed CI menambah confidence tanpa mengubah status penerimaan final. Keputusan owner D01-D06 tetap berlaku.

Continuation 04/05: correction f330725 activated and verified, no duplicate. See [Continuation 05](AZWORXQUANT_V6_3_CONTINUATION_05_REPORT.md) and [D07](AZWORXQUANT_V6_3_D07_SETTINGS_CONTRACT.md). No finding promoted to full acceptance. D01-D06 unchanged; V62-05 blocked on D07, not all unrelated tasks.
