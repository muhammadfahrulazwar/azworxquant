# Mission 15 — Runbook operator AI Gateway

Gateway berjalan di runtime riset dengan input numerik per peran dari observasi development fixture sintetis yang disetujui. Bukti dapat mencakup close sintetis, kategori struktur yang diizinkan dan ringkasan benchmark sintetis. Isi memori, path, harga historis dan data holdout tidak dikirim. Inferensi menghasilkan catatan riset dan tidak memiliki akses ke order maupun konfigurasi risiko.

## Demo tanpa layanan eksternal

Dari root repositori, jalankan:

```sh
python -m tools.run_mission15_gateway --output-dir /tmp/aq-mission15-demo
```

Gunakan direktori kosong di luar checkout. Hasil yang diharapkan adalah tujuh opini `mock-ai`, tujuh request mock berhasil yang terbagi di antara dua profil, dan `external_inference_succeeded=false`. Untuk menghasilkan HTML, tambahkan `--bundle /path/to/bundle.js --license /path/to/LICENSE` dengan aset Lightweight Charts 5.3.0 yang diverifikasi oleh dashboard. Contoh unduhan sama dengan workflow Foundation CI. Buka `dashboard.html` dan lihat bagian **AI Gateway**.

## Menambahkan provider kompatibel

1. Periksa dokumentasi provider untuk aplikasi riset. Catat URL HTTPS, path Chat Completions, apakah endpoint model tersedia, ID model yang dilaporkan dalam respons, format JSON, tarif, dan apakah akun dapat mengenakan biaya tambahan. Untuk Chat Completions, gateway memerlukan `choices[0].message.content` JSON, `finish_reason: stop`, dan `model` yang cocok persis atau tercantum dalam alias eksplisit profil.
2. Salin `configs/ai_gateway.example.json` ke direktori konfigurasi lokal di luar repositori. Ubah ID profil dan nama tampilan jika perlu. Isi `api_base_url` dengan prefix API yang telah ditinjau, misalnya suffix `/v1` jika didokumentasikan. Isi `chat_path` dengan suffix endpoint. Pilih `execution: remote` dan `non_loopback_approved: true` untuk origin HTTPS yang disetujui. Untuk gateway lokal, pilih `local` dan gunakan `localhost`, `127.0.0.1`, atau `[::1]`.
3. Isi `api_key_env_var` dengan nama variabel unik. Isi `models` dengan allowlist eksplisit dan jadikan salah satunya `default_model`. Gunakan `models_path: "/models"` jika kontraknya tersedia, atau biarkan kosong dan verifikasi model secara manual. Discovery hanya menyaring allowlist.
4. Pilih tier harga. Gunakan `unknown` selama biaya belum terverifikasi. Hanya gunakan `free` untuk model dengan tarif nol yang telah diverifikasi. Untuk kuota tanpa overage otomatis, gunakan `subscription` dengan `subscription_requests` konservatif. Untuk harga berbayar, isi `fixed_nano_usd` per request dan/atau `max_nano_usd_per_token` sebagai batas atas tarif token. Satu USD adalah 1.000.000.000 nano-USD, dan tarif 1 USD per satu juta token sama dengan 1.000 nano-USD/token. Bulatkan tarif ke atas dan gunakan tarif terbesar yang relevan untuk input, output, reasoning, dan tier konteks. Jika kelipatan harga, markup, atau otorisasi belanja belum jelas, pertahankan `unknown`.
5. Sesuaikan batas `requests`, `tokens`, dan `spend_nano_usd` untuk profil maupun sesi. Atur rute setiap peran lewat `routes`. Kandidat lanjutan adalah fallback eksplisit untuk kegagalan transport sementara dan hanya dipakai pada tier biaya yang sama. Set `enabled: false` untuk menonaktifkan profil. Ulangi validasi setelah setiap edit.

```sh
python -m azworxquant.v6.runtime --provider-config /path/to/gateway.json --validate-provider-config
```

Validasi lokal tidak membuka jaringan. Dengan Bash, set key melalui prompt tersembunyi dalam sesi terminal setempat:

```sh
read -rs -p 'Provider API key: ' AZWORX_CUSTOM_A_API_KEY
export AZWORX_CUSTOM_A_API_KEY
printf '\n'
```

Aktifkan profil dan pilih mode `free-only`, `subscription-allowed`, atau `budget-controlled` sesuai otorisasi. Bila discovery terdokumentasi, cek persinggungan allowlist terlebih dahulu:

```sh
python -m azworxquant.v6.runtime --provider-config /path/to/gateway.json --discover-models
```

Discovery adalah GET berukuran terbatas dan tidak mengirim prompt. Status `manual-allowlist` memerlukan verifikasi operator. Kode keluar 1 berarti setidaknya satu discovery gagal. Konfirmasi hasil discovery lalu jalankan smoke inferensi sintetis di laptop hanya setelah owner menyetujui endpoint dan biaya:

```sh
python -m azworxquant.v6.runtime --demo --engine stdlib-reference \
  --provider-config /path/to/gateway.json --verify-provider-models
unset AZWORX_CUSTOM_A_API_KEY
```

Demo umum menjalankan dua siklus. Batasi `limits.requests` sesi ke 7 untuk satu putaran percobaan tanpa retry. Status `external-ai` menunjukkan respons baru dari transport nyata yang lolos validasi. Status `deterministic-fallback` memiliki alasan di event gateway. Untuk mode `budget-controlled`, `--authorize-paid-inference` merupakan izin tambahan per eksekusi dan hanya boleh ditambahkan oleh operator yang menyetujui anggarannya.

## OpenCode Go

Konfigurasi embedding memakai `openai-compatible`, origin `https://opencode.ai/inference/go/openai/v1`, kapabilitas `["embedding"]`, path `/embeddings`, ID model Go yang telah ditinjau, dan dimensi yang didukung. Decision memakai `opencode-go-system-one`, origin `https://opencode.ai/inference/go/systemone/v1`, kapabilitas `["decision"]`, `chat_path: "/systemone"`, dan `jev-1.14`. Gateway memverifikasi respons `jev-1.14.0` sesuai contoh kontrak TypeSafe. Dua kemampuan ini diakses lewat metode `embed` dan `decide` dalam sesi runtime tepercaya. Profil dapat memakai referensi key bersama dengan origin dan trust boundary yang sama sebagaimana dijelaskan di bawah.

Cek pemakaian akun di Console dan matikan Extra Usage sebelum menandai layanan sebagai subscription. Penghitung lokal hanya mencatat percobaan sesi. Dokumentasi Go menjelaskan `/v1/models`, `/v1/usage` dan batas pemakaian bulanan. Gateway dapat mengambil meter akun Go melalui perintah `--provider-usage`. Meter akun dilaporkan terpisah dari counter lokal. Chat Go untuk traffic coding-agent ditolak pada origin resmi. [Dokumentasi OpenCode Go](https://opencode.ai/docs/console/go/) · [Kontrak TypeSafe Choice](https://docs.typesafe.ai/primitives/choice.md)

## Mission 15B — identitas respons, key bersama, dan kuota

Tambahkan `model_aliases` hanya setelah memverifikasi identitas respons. Alias berlaku untuk satu profil dan satu ID permintaan. Contoh dari sesi 9Router Mission 14:

```json
{
  "model_aliases": {
    "oc/deepseek-v4.1-flash-free": "deepseek-v4.1-flash-free"
  }
}
```

Masukkan ID permintaan di `models` dan `routes`. Discovery dapat menemukan ID permintaan atau alias yang telah disetujui. Gateway selalu mengirim ID permintaan dan menyimpan model yang benar-benar dikembalikan jika identitasnya lolos validasi.

Profil yang harus menggunakan satu key, misalnya embedding dan Decision OpenCode Go, memakai `api_key_env_var` dan `credential_boundary` yang sama. Skema, hostname, port efektif dan autentikasi harus sama. Path inference tetap terbatas pada path yang disetujui dalam profil. Pakai referensi environment terpisah untuk origin berbeda.

Untuk Go subscription, matikan **Extra Usage** pada akun provider, lalu set `subscription_overages_disabled: true` di profil yang sudah diperiksa. Lihat kuota akun dari laptop setelah mengotorisasi GET ke origin yang dikonfigurasi:

```sh
python -m azworxquant.v6.runtime --provider-config /path/to/gateway.json --provider-usage go_embed
```

Laporan akun menampilkan persentase terpakai, persentase tersisa dan waktu reset untuk rolling, weekly, dan monthly. Status habis, tak tersedia atau snapshot yang lebih dari lima menit memblokir inference subscription Go. Snapshot persentase bukan jaminan kuota per request dan API ini tidak mengembalikan status Extra Usage. Counter lokal memakai plafon terendah dari semua model subscription pada origin yang sama. Dengan demikian, mengganti model, profil, atau key pada origin itu tidak menambah kuota sesi. Akun terpisah pada origin yang sama ikut berbagi plafon lokal secara konservatif.

## Mission 15B — satu percobaan inference lokal

Setelah memeriksa endpoint, identitas model dan biaya, jalankan perintah berikut di laptop dengan konfigurasi yang disimpan di luar repo:

```sh
python -m tools.run_mission15b_smoke --config /path/to/gateway.json \
  --provider my_gateway --model vendor/model-id --authorize-endpoint --authorize-cost --prompt-key
```

Hilangkan `--prompt-key` jika environment telah diisi. Launcher memverifikasi fixture sintetis, lalu memilih satu profil dan satu model. Discovery dan akun Go dapat menambah GET metadata untuk profil itu. Inference hanya memiliki satu percobaan, tanpa retry atau fallback, dan tetap tunduk pada batas sesi/provider. Kode keluar 0 berarti respons lolos kontrak. Kode 1 berarti inference gagal atau diblokir oleh kebijakan. Kode 2 menunjukkan argumen atau konfigurasi awal tidak valid. Hasil memuat model diminta dan dikembalikan, latensi, finish reason jika tersedia, token, biaya perkiraan dan mode eksekusi.
