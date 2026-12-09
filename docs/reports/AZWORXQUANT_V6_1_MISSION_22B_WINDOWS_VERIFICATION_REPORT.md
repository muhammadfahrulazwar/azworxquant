# Mission 22B — audit broker dan verifikasi Cloud

**Tanggal** 8 Desember 2026 WIB
**Branch** `feature/v6-integration-mvp`
**Commit yang diaudit** `8321b0e99d1754a550f809976c88b56761c9a149`

## Reproduksi dan verifikasi integrasi

Pada commit yang diaudit, job Terminal berstatus `completed`, tetapi trace terminal berhenti dengan `transport_failed` dan nol siklus selesai. Percobaan `MacroAnalyst` gagal sebelum request HTTP. Traceback supervisor menunjukkan `NameError` pada `json.loads` dan handler `json.JSONDecodeError`. Handler IPC mengembalikan `provider_unavailable`, lalu Gateway lama menormalkan kode itu menjadi `transport_failed`. Tidak ada tahap proposal. Klaim 5/5 lulus pada laporan Windows sebelumnya tidak digunakan sebagai bukti untuk revisi yang diaudit.

Tes end-to-end memasukkan kredensial sintetis melalui endpoint terautentikasi, menjalankan worker terisolasi, dan mengamati POST yang dilakukan supervisor ke provider HTTP loopback terkontrol. Respons protokol yang disimulasikan memiliki label `external-mock` di Council dan proposal, dengan metadata percobaan `transport: mock`.

| Skenario | Stop terminal | Percobaan Council | Error broker | Validasi proposal |
| --- | --- | ---: | --- | --- |
| Respons valid | `maximum_cycle_count` | 7 | Tidak ada | Diterima, parameter dan sitasi development diverifikasi |
| Parameter di luar grid | `provider_proposal_rejected` | 5 | Tidak ada | Ditolak sebelum tahap proposal |
| HTTP 401 | `authentication_failed` | 1 | `authentication_failed` | Tidak tercapai |

[Manifest bukti](../v6/MISSION_22B_EVIDENCE.json) · [Trace Council dan proposal](../../evidence/mission22b-broker-trace.json)

## Audit anggaran supervisor

- Broker memverifikasi provider aktif, route, model, capability, payload, konteks, kredensial, tier, serta otorisasi biaya sebelum memakai transport. Reservasi token mengambil panjang body UTF-8, tambahan framing 64, dan batas output pada request. Reservasi biaya memakai batas harga model atas jumlah token tersebut.
- Batas sesi dan registry, serta batas request, token dan biaya provider, diperiksa terhadap ledger supervisor. Registry dan provider dihitung per job. Kuota subscription per origin dibagi lintas job dalam workspace dan memakai kuota konfigurasi terkecil yang berlaku. Mode `free-only` menolak subscription. OpenCode Go ditolak melalui broker ini karena allowance terverifikasi belum tersedia.
- Transaksi SQLite `BEGIN IMMEDIATE` dengan `synchronous=FULL` menyelesaikan reservasi sebelum I/O. Timeout atau crash tidak mengembalikan kuota. Fingerprint kanonis per job dan siklus memblokir replay request. Nama berkas IPC per peluncuran dan ID request mencegah worker baru menerima balasan lama. Checkpoint Council yang terputus dihentikan dengan `uncertain_provider_attempt`. Job lama dengan ledger JSON dihentikan sebelum broker melakukan request baru karena ledger lama tidak memiliki reservasi input yang dapat direkonsiliasi.
- Pemakaian yang dilaporkan melebihi reservasi dicatat sebagai overage; error pemakaian dan overage menghentikan pengiriman berikutnya untuk job itu. Kredensial tetap di supervisor. Log menyimpan kode error yang sudah dikenal.
- Tiga dashboard regresi yang sebelumnya membuka URL `file://` menjalankan assertion yang sama lewat server HTTP loopback yang hanya menyajikan HTML fixture.

## Regresi Cloud dan verifikasi operator

Hasil dan versi aktual dicatat pada [manifest bukti](../v6/MISSION_22B_EVIDENCE.json).

Verifikasi Windows pada revisi perbaikan masih diperlukan untuk launcher PowerShell 5.1, deteksi `.venv` dan konflik port, login dan alur browser Microsoft Edge, persisten workspace `%LOCALAPPDATA%`, dan restart/unlock file supervisor pada Windows. Riwayat ketersediaan distro WSL2 Ubuntu 24.04 bukan bukti pengujian ulang alur Windows-ke-WSL2 atau artefak Chronos pada revisi ini.

Inferensi provider nyata dan entri kredensial operator tidak dijalankan. Tiga gate admisi historis tetap tertutup. Tidak ada data historis privat yang dipakai, perubahan batas risiko, atau pekerjaan Mission 23. Draft PR #2 tetap terbuka untuk review.
