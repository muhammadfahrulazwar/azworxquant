# Mission 22 — Runbook riset sintetis terintegrasi

## Jalankan Terminal loopback

Gunakan lingkungan Terminal dan aset grafik yang telah dipin pada [runbook Mission 18](MISSION_18_RUNBOOK.md). Siapkan konfigurasi mock di luar checkout dan jalankan dari root repo.

```sh
mkdir -p /tmp/aq22-operator
cp configs/research_gateway.mock.json /tmp/aq22-operator/provider.json
printf '%s\n' '{"candidate_index":0}' > /tmp/aq22-operator/mock.json
python -m azworxquant.v6.terminal --workspace /tmp/aq22-operator/jobs --no-browser \
  --provider-config /tmp/aq22-operator/provider.json --research-mock /tmp/aq22-operator/mock.json \
  --bundle /path/to/lightweight-charts.standalone.production.js --license /path/to/LICENSE
```

Buka **Research Orchestrator**, pilih **Aligned market, macro and forecasts**, tetapkan satu siklus, pilih **Deterministic**, lalu jalankan sesi A. Pada sesi B pilih ID sesi A pada **Reuse verified source session**, gunakan **Configured Gateway mock**, lalu jalankan kembali. Kolom **Source** mengidentifikasi asal proposal. Tabel **Reused development memory** menampilkan sumber sesi, episode, eksperimen dan trial development. API menerima hingga delapan ID sesi eksplisit. Sumber harus selesai, berada dalam workspace yang sama, mempunyai fingerprint fixture, grid dan kebijakan yang cocok, serta memuat episode dan batch yang lolos verifikasi.

Untuk membandingkan pengaruh dua respons mock, buat dua sesi tanpa memori, satu dengan `candidate_index: 0` dan satu dengan `candidate_index: 1`. Ubah file mock saat tidak ada sesi aktif. Profil dan skrip diikat ke checkpoint saat sesi dimulai. File konfigurasi Gateway menentukan provider, model, alias, role route dan fallback. Seluruh byte respons berasal dari transport in-process. Worker Terminal tidak membuka koneksi jaringan. Sesi dengan anggaran pendek berhenti secara eksplisit.

## Chronos-Bolt Tiny di CPU

Gunakan lingkungan Linux x86-64 yang memenuhi lock Mission 16 dan siapkan checkout bersih Chronos pada `e92ce1f306e69c4a2f734057178dc33b7d11e218`. Siapkan model `amazon/chronos-bolt-tiny` revisi `a0e552de83495b5c28c14c71c374f3e33280b340`. Hash artefak diverifikasi oleh loader lama. Ikuti [runbook Mission 16](MISSION_16_RUNBOOK.md) untuk lingkungan CPU.

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 /path/to/chronos-venv/bin/python \
  -m tools.run_mission22_chronos --source /path/to/chronos-forecasting \
  --model /path/to/chronos-bolt-tiny --output /tmp/aq22-operator/chronos.json
```

Tambahkan `--research-chronos /tmp/aq22-operator/chronos.json` ketika meluncurkan Terminal. Pilih **Require Chronos-Bolt** untuk skenario yang mengharuskan artefak tersebut. Tanpa artefak, statistik dan macro tetap tersedia. Simpan hash dan salinan artefak ketika memindahkan hasil. Loader membatasi ukuran, memverifikasi segel, model serta versi dan mencocokkan ulang setiap origin, konteks, target dan resolusi pada fixture yang dipin. Gunakan artefak hasil proses lokal yang Anda kendalikan.

## Uji dan pemulihan

Jalankan suite dari [runbook Mission 20](MISSION_20_RUNBOOK.md). Untuk jalur Mission 22, tetapkan `AQ_M22_CHRONOS` ke artefak terverifikasi. Tetapkan `AQ_M22_SCREENSHOTS` dan `AQ_M22_TRACES` ke direktori di luar checkout untuk menyimpan tangkapan layar dan trace skenario selama suite. Perintah terfokus:

```sh
python -m unittest discover -s tests -p 'test_v6_mission22.py' -v
```

Gunakan tombol **Cancel session** untuk penghentian operator. Setelah supervisor terputus, gunakan workspace dan sumber yang sama lalu pilih **Resume session** pada job yang dapat dipulihkan. Percobaan provider yang masih pending ditandai tidak pasti dan tidak diulang. Replay yang sudah tersegel dapat dipakai dari cache. Hasil fold yang berulang kali dieksplorasi tetap berstatus eksploratori.

## Validasi provider nyata di masa depan

Setelah persetujuan endpoint, akun, dan batas biaya lokal, jalankan prosedur smoke satu permintaan pada [runbook Gateway](MISSION_15_RUNBOOK.md). Profil contoh dalam misi ini menggunakan domain `.invalid` khusus mock. Simpan key dalam environment operator sesuai profil Gateway. Jalur Terminal Mission 22 tetap memakai mock atau deterministik. Smoke lama menilai konektivitas dan kontrak deployment. Validasi respons proposal dan sesi penuh melalui jaringan masih memerlukan cakupan terpisah. Ketiga gate admisi historis berlaku secara independen.
