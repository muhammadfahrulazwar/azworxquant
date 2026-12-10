# V6.3 — Register seluruh 29 finding

SHA audit awal: `ce1e6133a59784f3b29db4c32fda85311e641840` (Master Mission). SHA kerja terakhir: `6e78b9f06a5052c0308de43c2ab648c99f9ac71c`. Prioritas mengikuti Master Mission. Status implementasi berbeda dari disposisi acceptance. `UNVERIFIED` tidak berarti bug terbukti, sedangkan `BLOCKED` berarti ada batas keputusan spesifik. Referensi kode awal adalah lokasi dari Master Mission kecuali disebut diperiksa ulang. Commit pendek di bawah dapat diakses melalui https://github.com/muhammadfahrulazwar/azworxquant/commit/ dan SHA lengkap di laporan implementasi.

| ID | Prioritas | Implementasi | Acceptance | Bukti/kontrak dan perubahan | Risiko residual / tindakan review |
|---|---|---|---|---|---|
| 1.1 | P0 | Ditahan | BLOCKED | Master: runtime/backtest/lab memiliki semantik berbeda; tidak diubah | D01: keputusan kontrak dan versi, oracle independen |
| 1.2 | P0 | Implemented 6408b5a | PARTIAL / UNVERIFIED | Unchanged init=False, default 4; asdict preserved | Owner interpretation of constructor contract unresolved |
| 1.3 | P0 | Implemented 7b51f2e | SATISFIED (CORE) | Explicit ValueError; normal/-O regression lulus di CI terdahulu; b114359 17/17 | Final SHA dan digest receipt historis lengkap pending |
| 2.1 | P1 | Partial e6b4980, af1ef1f | SATISFIED (CODE) | Internal analytical reader and read-only gate status, compatibility wrappers | Full installed Terminal and exhaustive runtime import scan pending |
| 2.2 | P1 | Partial d9969a6, 6a0d553 | PARTIAL / UNVERIFIED | C07 802d16f + 6e78b9f: six immutable resources; installed wheel smoke 4/4 | Remaining protected/native references and full installed worker verification open |
| 2.3 | P1 | Partial d9969a6, 6a0d553 | PARTIAL / UNVERIFIED | C07 clean non-editable installed Terminal smoke 4/4, pinned dependencies and privacy allowlist | Full installed execution/acceptance not claimed |
| 3.1 | P1 | Partial 66015f3, 1105874, 8d9a8fd, ddbf4ff, 7ca3c80, dd42f37 | PARTIAL / UNVERIFIED | C07 async emergency route and immediate lock reacquire before child exit verified | Full multi-process lifecycle/stress open |
| 3.2 | P2 | Partial | PARTIAL / UNVERIFIED | Pyrefly NOT_RUN; executable/module absent; no approved checker-specific version/hash found | Authorized pin, artifact and baseline diagnostics required |
| 4.1 | P2 | Partial | DEFERRED_WITH_REASON | Ekstraksi helper settings dan evidence reader; tidak ada rewrite | Characterization/dependency map sebelum refaktor tambahan |
| 4.2 | P2 | Belum diubah | DEFERRED_WITH_REASON | Kontrak gateway/provider tidak disatukan | Peta auth, budget, redaksi dan mock dulu |
| 5.1 | P1 | Ditahan | BLOCKED | Master/ADR 0005: seleksi kumulatif tidak diubah | D02; jangan tuning atau klaim overfitting aktual |
| 5.2 | P1 | Belum diubah | NOT_STARTED | Konfigurasi simulasi tidak diubah | Inventaris versi dan hash tanpa perubahan semantik |
| 5.3 | P1 | Belum diubah | NOT_STARTED | Reader bukti sintetis dipindah, tidak ada benchmark baru | Benchmark kapasitas sintetis deterministik; data nyata tetap D03 |
| 6.1 | P3 | Partial ddbf4ff, 27e1877, f330725, c444d58, 79134b7, 79b0be8, dd42f37 | PARTIAL / UNVERIFIED | C07 async and recovery checkpoints 17/17 each; final 16/17 PASS, 0 FAIL, 1 pending | Historical intermittent failures separately unresolved; 58 skips classified |
| 6.2 | P3 | Partial | PARTIAL / UNVERIFIED | 73/73 protected Git blobs identical through 6e78b9f; P10 and requirement unchanged | Full receipt verification remains open |
| V62-01 | P0 | Ditahan | BLOCKED | Master: biaya/jurnal penutupan virtual | D01; accounting tidak diubah |
| V62-02 | P0 | Partial 388c556, b114359 | PARTIAL / UNVERIFIED | C07 async stop guard; lock contention, SQLite latch, generation tests | Full cross-instance/process engine acceptance open |
| V62-03 | P0 | Ditahan | BLOCKED | Master: denominator exposure virtual | D01; tidak ubah cash/equity |
| V62-04 | P1 | Implemented 2f3d173 | SATISFIED (CORE) | runtime direct dispatch menolak explicit native unsupported; terminal_jobs sudah menolak; prefix harness 3/3 | Full regression final SHA pending; auto tetap lama |
| V62-05 | P1 | Partial D07 79134b7, 79b0be8, dd42f37 | PARTIAL / UNVERIFIED | C07 9213241: explicit resume after four process-interruption boundaries, local 9/9 existing recovery tests | No power-loss durability claim; runtime external-edit quarantine/stress open |
| V62-06 | P1 | Belum diubah | NOT_STARTED | Master: populasi statistik dan sentinel | Definisi metrik, nullable UI dan fixture >50 belum diuji |
| V62-07 | P2 | Belum diubah | NOT_STARTED | Master: proposal/diagnostik | Reproduksi dampak dahulu, tidak ubah strategi |
| V62-08 | P1 | Belum diubah | NOT_STARTED | Master: saldo awal/settings duplikat | Tidak reset akun; D01 jika perubahan semantik |
| V62-09 | P2 | Belum diubah | NOT_STARTED | Master: health/security berbeda | Peta authorization/availability/readiness; jangan ubah boolean sembarang |
| CR-01 | P0 | Ditahan | BLOCKED | Master: jurnal penutupan darurat | D01; konsistensi virtual dan rollback harus diuji |
| CR-02 | P0 | Implemented lifecycle 388c556, b114359 | PARTIAL / UNVERIFIED | C07 emergency stop offloaded, coalesced and shielded; pending guard fail-closed | Full stress and D01 accounting journal open |
| CR-03 | P1 | Partial 7ca3c80, dd42f37 | PARTIAL / UNVERIFIED | C07 immediate ownership reacquisition while child alive; hosted Windows test passed | Full multi-process workspace stress open |
| CR-04 | Constraint | Partial 823bab5, 50a670e, 92ad1c2, 79134b7, 79b0be8, dd42f37 | PARTIAL / UNVERIFIED | C07 strict identity, exact validated candidate, no auto marker clearing | Other connector boundaries/full acceptance open |
| CR-05 | Constraint | Diterapkan pada laporan | SATISFIED (PROCESS) | D07 approved before runtime, 29-ID register, 79b0be8 17/17, dd42f37 17/17 PASS, 0 FAIL, 0 pending | Final documentation CI and independent review open |

Tidak ada finding yang diberi acceptance penuh pada final SHA yang belum lulus seluruh matriks. Koreksi implementasi 1.2, 1.3, V62-04 dan CR-02 lifecycle; cakupan partial 2.1, 3.1, V62-02, V62-05 dan CR-04, plus dokumentasi/type/refactor terbatas. Rincian batch dan bukti: [Continuation 02](AZWORXQUANT_V6_3_CONTINUATION_02_REPORT.md). Status sumber audit lama bukan klaim reproduksi runtime.

Continuation 03: [laporan dan log](AZWORXQUANT_V6_3_CONTINUATION_03_REPORT.md). Bukti core wheel, lintas proses dan reviewed CI menambah confidence tanpa mengubah status penerimaan final. Keputusan owner D01-D06 tetap berlaku.

Continuation 04/05: correction f330725 activated and verified, no duplicate. See [Continuation 05](AZWORXQUANT_V6_3_CONTINUATION_05_REPORT.md) and [D07](AZWORXQUANT_V6_3_D07_SETTINGS_CONTRACT.md). No finding promoted to full acceptance. D01-D06 unchanged; V62-05 blocked on D07, not all unrelated tasks.


Continuation 06: D07 approved and implemented within scope; V62-05 no longer decision-blocked, acceptance UNVERIFIED. All 29 findings retained. [C06](AZWORXQUANT_V6_3_CONTINUATION_06_REPORT.md), [approved D07](AZWORXQUANT_V6_3_D07_APPROVED_DECISION.md). D01–D06 unchanged.


## Continuation 07 — rekonsiliasi

4 satisfied pada batas core/code/process, 12 partial/unverified, 5 blocked, 6 not started, 2 deferred. SATISFIED pada batas tersebut bukan full acceptance. D03 adalah keputusan terpisah, bukan finding ke-30. D01–D06 tetap; D07 dipertahankan. Lihat [laporan C07](AZWORXQUANT_V6_3_CONTINUATION_07_REPORT.md), [audit skip](AZWORXQUANT_V6_3_C07_SKIP_AUDIT.md), dan [temuan tambahan](AZWORXQUANT_V6_3_C07_ADDITIONAL_FINDINGS.md).
