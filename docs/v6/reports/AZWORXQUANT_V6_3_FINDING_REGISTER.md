# V6.3 — Register seluruh 29 finding

SHA audit awal: `ce1e6133a59784f3b29db4c32fda85311e641840` (Master Mission). SHA kerja terakhir: `b114359d3803814918ab196f90f348637852cf4e`. Prioritas mengikuti Master Mission. Status implementasi berbeda dari disposisi acceptance. `UNVERIFIED` tidak berarti bug terbukti, sedangkan `BLOCKED` berarti ada batas keputusan spesifik. Referensi kode awal adalah lokasi dari Master Mission kecuali disebut diperiksa ulang. Commit pendek di bawah dapat diakses melalui https://github.com/muhammadfahrulazwar/azworxquant/commit/ dan SHA lengkap di laporan implementasi.

| ID | Prioritas | Implementasi | Acceptance | Bukti/kontrak dan perubahan | Risiko residual / tindakan review |
|---|---|---|---|---|---|
| 1.1 | P0 | Ditahan | BLOCKED | Master: runtime/backtest/lab memiliki semantik berbeda; tidak diubah | D01: keputusan kontrak dan versi, oracle independen |
| 1.2 | P0 | Implemented 6408b5a | UNVERIFIED | Field init=False; constructor/default dan digest policy schema 1 identik; 3 tes CI Linux/Windows 3.13 lulus pada 1105874 | Final SHA dan verifikasi evidence historis menyeluruh pending |
| 1.3 | P0 | Implemented 7b51f2e | UNVERIFIED | strategy_lab: assert diganti ValueError; 3 tes lokal, tes normal/-O lulus di CI 823bab5 dan e6b4980 | Acceptance pada final SHA dan digest historis belum lengkap |
| 2.1 | P1 | Partial e6b4980 | UNVERIFIED | terminal_evidence kini impor reader internal, CLI lama re-export; 3 tes lokal dan CI core lulus | terminal.py masih impor tools.mission14_pilot; clean wheel belum lulus |
| 2.2 | P1 | Belum diubah | UNVERIFIED | Inspeksi runtime, terminal, admission: masih ada parents[2] | Klasifikasi resource immutable, workspace dan gate; jangan membuka admission |
| 2.3 | P1 | Belum diubah | UNVERIFIED | pyproject diperiksa: tanpa backend build eksplisit atau entry point | Build lock, package-data, distribusi bersih dan privacy belum diuji |
| 3.1 | P1 | Partial 66015f3, 1105874 | UNVERIFIED | Helper jobs.sqlite satu proses; 4 tes SQLite lokal/CI lulus, NameError regresi diperbaiki dan CI 1105874 17/17 | Windows Mission 21 timeout pada 388c556; root cause, cross-process dan domain lain terbuka |
| 3.2 | P2 | Partial | UNVERIFIED | Helper settings memiliki type annotations, tidak ada baseline Pyrefly | Pyrefly terpin belum dijalankan |
| 4.1 | P2 | Partial | DEFERRED_WITH_REASON | Ekstraksi helper settings dan evidence reader; tidak ada rewrite | Characterization/dependency map sebelum refaktor tambahan |
| 4.2 | P2 | Belum diubah | DEFERRED_WITH_REASON | Kontrak gateway/provider tidak disatukan | Peta auth, budget, redaksi dan mock dulu |
| 5.1 | P1 | Ditahan | BLOCKED | Master/ADR 0005: seleksi kumulatif tidak diubah | D02; jangan tuning atau klaim overfitting aktual |
| 5.2 | P1 | Belum diubah | UNVERIFIED | Konfigurasi simulasi tidak diubah | Inventaris versi dan hash tanpa perubahan semantik |
| 5.3 | P1 | Belum diubah | UNVERIFIED | Reader bukti sintetis dipindah, tidak ada benchmark baru | Benchmark kapasitas sintetis deterministik; data nyata tetap D03 |
| 6.1 | P3 | Partial | UNVERIFIED | Tes baru ditambah; failure Mission 22 Windows 3.12 diperiksa | Profil test dan reproduksi akar failure belum selesai; tidak mengubah timeout/skip |
| 6.2 | P3 | Partial | UNVERIFIED | Laporan/indeks baru; tidak memindahkan history | Validasi semua tautan dan digest belum lengkap |
| V62-01 | P0 | Ditahan | BLOCKED | Master: biaya/jurnal penutupan virtual | D01; accounting tidak diubah |
| V62-02 | P0 | Partial 388c556, b114359 | UNVERIFIED | Generation guard, latch route tanpa join, 3 mock regression dan persistence Linux core lulus; tes mounted route ditambah | Final browser/API, direct engine lintas instance/proses, approval dan duplikasi belum lengkap |
| V62-03 | P0 | Ditahan | BLOCKED | Master: denominator exposure virtual | D01; tidak ubah cash/equity |
| V62-04 | P1 | Implemented 2f3d173 | UNVERIFIED | runtime direct dispatch menolak explicit native unsupported; terminal_jobs sudah menolak; prefix harness 3/3 | Full regression final SHA pending; auto tetap lama |
| V62-05 | P1 | Partial 823bab5, 1460351 | UNVERIFIED | URL malformed/userinfo tidak direfleksi; atomic RMW untuk tiga writer teridentifikasi; 6 storage tes + endpoint CI Linux lulus | Lock process-local; power-loss, multi-process ownership, URL downstream/legacy dan final Windows perlu verifikasi |
| V62-06 | P1 | Belum diubah | UNVERIFIED | Master: populasi statistik dan sentinel | Definisi metrik, nullable UI dan fixture >50 belum diuji |
| V62-07 | P2 | Belum diubah | UNVERIFIED | Master: proposal/diagnostik | Reproduksi dampak dahulu, tidak ubah strategi |
| V62-08 | P1 | Belum diubah | UNVERIFIED | Master: saldo awal/settings duplikat | Tidak reset akun; D01 jika perubahan semantik |
| V62-09 | P2 | Belum diubah | UNVERIFIED | Master: health/security berbeda | Peta authorization/availability/readiness; jangan ubah boolean sembarang |
| CR-01 | P0 | Ditahan | BLOCKED | Master: jurnal penutupan darurat | D01; konsistensi virtual dan rollback harus diuji |
| CR-02 | P0 | Implemented lifecycle 388c556, b114359 | UNVERIFIED | State stopping, stop_requested dan termination_confirmed terpisah; clear blocked ketika worker aktif; event tests lulus pada Linux core | Final API/browser, concurrency stress/restart menyeluruh pending |
| CR-03 | P1 | Dipertahankan | UNVERIFIED | Lock ownership fail-fast tidak diubah | Verifikasi dua owner terkontrol sebelum disposisi NOT_A_BUG final |
| CR-04 | Constraint | Partial 823bab5 | UNVERIFIED | Loopback localhost/127.0.0.1/IPv6 sintaks tetap diterima; downstream auth tidak diubah; CI commit URL 17/17 | Bukan otorisasi koneksi; query/path dan legacy data belum diaudit penuh |
| CR-05 | Constraint | Diterapkan pada laporan | UNVERIFIED | Fase 0–7 dan register lengkap; independent review tidak diasumsikan | Gate akhir tetap terbuka |

Tidak ada finding yang diberi acceptance penuh pada final SHA yang belum lulus seluruh matriks. Koreksi implementasi 1.2, 1.3, V62-04 dan CR-02 lifecycle; cakupan partial 2.1, 3.1, V62-02, V62-05 dan CR-04, plus dokumentasi/type/refactor terbatas. Rincian batch dan bukti: [Continuation 02](AZWORXQUANT_V6_3_CONTINUATION_02_REPORT.md). Status sumber audit lama bukan klaim reproduksi runtime.
