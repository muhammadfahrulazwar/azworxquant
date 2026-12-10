# V6.3 — Keputusan kontrak dan batas kompatibilitas

1. Manifest mismatch: ValueError eksplisit menggantikan assert; validasi tetap aktif pada python -O. Format manifest lama dan reader historis tidak ditimpa. Hash software baru dapat berubah karena source berubah; tidak reseal bukti lama.
2. URL settings: error malformed konstan, userinfo/port malformed ditolak. Sintaks loopback tetap valid. Ini bukan validator otorisasi jaringan dan tidak membuka akses. Credential yang terselip di query/path dan record legacy URL memerlukan audit lanjut. Tidak ada panggilan provider.
3. Settings persistence: satu RLock tingkat proses mencakup read/modify/replace; temp file di direktori yang sama, flush/fsync lalu replace; risk object terbaru dipertahankan. File rusak tidak ditimpa oleh writer. Kegagalan save memberi HTTP 500 `settings_persist_failed` dan session secrets tidak berubah. Load fallback lama untuk data tidak terbaca tetap dipertahankan; jangan menganggap seluruh startup fail-closed sudah diaudit. Lock bukan lintas proses, directory fsync/power-loss belum dibuktikan; cleanup error temp dapat menyisakan file tersanitasi. Tidak ada perubahan batas risiko, saldo atau accounting.
4. Reader bukti analitik: fungsi verifikasi persis dipindahkan; wrapper import lama tetap tersedia. Tidak mengubah schema, digest, format atau data; bukan bukti clean wheel.
5. Engine dispatch: explicit unsupported ditolak sebelum masuk reference, selaras terminal_jobs; auto dan isi simulator tidak diubah. Source-hash hasil baru dapat berubah, artefak lama tetap terpisah. Tidak membuka engine native yang belum diadmisikan.

Keputusan owner yang tetap ditahan: D01 accounting, exposure, jurnal dan penyatuan semantik; D02 evaluasi/seleksi; D03 native RC10 dan data nyata; D04 provider eksternal/biaya; D05 lisensi, relokasi evidence atau API incompatible; D06 target PR/merge. Tidak ada merge atau deploy. Perubahan di atas adalah hardening software, bukan perubahan strategi atau penambahan fitur.

## Continuation 02 — keputusan tambahan

6. Field max_entries memakai init=False, default dan constructor lama dipertahankan, policy digest default identik. Tidak menambah parameter strategi atau mengubah artefak lama.
7. Helper job database menyerialisasi transaksi dalam satu proses hingga close; URI mode=ro dan query_only/trusted_schema dipertahankan/diperketat. Tidak mengganti ownership fail-fast, timeout, journal mode, SQL reservation atau kontrak budget. Belum ada jaminan lintas proses/semua domain.
8. Runner generation invalidation menyelaraskan stop dengan mutasi lokal, tidak menunggu inference. State stopping dan field stop_requested/termination_confirmed ditambahkan; clear ketika worker belum selesai dan step saat latch aktif ditolak. Audit cancellation boleh dipertahankan; bukan fill. Kontrak biaya/accounting tidak diubah. Skenario direct engine lintas instance/proses, approval dan browser final tetap perlu review. Lihat laporan Continuation 02.

## Continuation 03 — keputusan tambahan

9. Writer settings menolak duplicate key, nonfinite JSON dan nonobject output sebelum replace; legacy read fallback tidak diubah. Saved AI base URL menolak delimiter/path yang tidak diterima gateway; error konstan, valid loopback dan downstream authorization tetap, generic Solana URL tidak diubah. Legacy credential/URL dan cross-process settings masih terbuka.
10. Core wheel memakai backend setuptools existing pin, allowlist package data dan default config byte-identik. Explicit config dan direktori configs CWD tetap precedence; di luar checkout tanpa configs gunakan packaged default. Config yang hilang/invalid tidak ditimpa. No runtime dependencies added. Source exporter menerima hanya resource TOML baru; reviewed release snapshots tetap. Optional installed Terminal startup belum diterima.
11. Diagnostik test Windows tidak mengubah timeout/expected value; spawned SQLite tests membedakan intentional lock rejection dari unexpected failure. Tidak mengubah owner/session lock policy atau semantik accounting.
