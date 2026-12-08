# Mission 15 — Runbook operator AI Gateway

Gateway berjalan di runtime riset dengan input berupa empat hitungan dari observasi pengembangan fixture sintetis yang disetujui. Council tidak mengirim harga, isi memori, path, atau data holdout. Inferensi menghasilkan catatan riset dan tidak memiliki akses ke order maupun konfigurasi risiko.

## Demo tanpa layanan eksternal

Dari root repositori, jalankan:

```sh
python -m tools.run_mission15_gateway --output-dir /tmp/aq-mission15-demo
```

Gunakan direktori kosong di luar checkout. Hasil yang diharapkan adalah tujuh opini `mock-ai`, tujuh request mock berhasil yang terbagi di antara dua profil, dan `external_inference_succeeded=false`. Untuk menghasilkan HTML, tambahkan `--bundle /path/to/bundle.js --license /path/to/LICENSE` dengan aset Lightweight Charts 5.3.0 yang diverifikasi oleh dashboard. Contoh unduhan sama dengan workflow Foundation CI. Buka `dashboard.html` dan lihat bagian **AI Gateway**.

## Menambahkan provider kompatibel

1. Periksa dokumentasi provider untuk aplikasi riset. Catat URL HTTPS, path Chat Completions, apakah endpoint model tersedia, ID model yang dilaporkan dalam respons, format JSON, tarif, dan apakah akun dapat mengenakan biaya tambahan. Untuk Chat Completions, gateway memerlukan `choices[0].message.content` JSON, `finish_reason: stop`, dan `model` yang cocok persis.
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

Konfigurasi embedding memakai `openai-compatible`, origin `https://opencode.ai/inference/go/openai/v1`, kapabilitas `["embedding"]`, path `/embeddings`, ID model Go yang telah ditinjau, dan dimensi yang didukung. Decision memakai `opencode-go-system-one`, origin `https://opencode.ai/inference/go/systemone/v1`, kapabilitas `["decision"]`, `chat_path: "/systemone"`, dan `jev-1.14`. Gateway memverifikasi respons `jev-1.14.0` sesuai contoh kontrak TypeSafe. Dua kemampuan ini diakses lewat metode `embed` dan `decide` dalam sesi runtime tepercaya. Profil tugas yang sama memakai referensi key terpisah bila origin atau profil berbeda.

Cek pemakaian akun di Console dan matikan Extra Usage sebelum menandai layanan sebagai subscription. Penghitung lokal hanya mencatat percobaan sesi. Dokumentasi Go menjelaskan `/v1/models`, `/v1/usage` dan batas pemakaian bulanan. Gateway tidak mengimpor kuota Go dari API tersebut. Chat Go untuk traffic coding-agent ditolak pada origin resmi. [Dokumentasi OpenCode Go](https://opencode.ai/docs/console/go/) · [Kontrak TypeSafe Choice](https://docs.typesafe.ai/primitives/choice.md)
