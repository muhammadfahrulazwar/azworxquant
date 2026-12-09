# Kompatibilitas provider dan akuntansi Gateway

Terminal mendukung endpoint OpenAI-compatible yang menyediakan `GET /models` dan respons chat terstruktur. **Test Connection** hanya memeriksa discovery, kredensial, dan keterdapatan route yang dipilih. Jika gateway mengiklankan route otomatis yang dikenali, Terminal dapat memilihnya. Isi **Route / Model override** untuk memilih combo atau model eksplisit. Combo loopback dapat memiliki daftar ID respons upstream yang disetujui. ID yang tidak sesuai profil ditolak.

Worker Council mengirim payload melalui IPC. Supervisor memvalidasi mode, profil, route, kapabilitas, dan izin biaya. Broker menahan kapasitas dalam transaksi SQLite sebelum transport. Gateway membaca hasil akuntansi broker saat menyajikan hasil Council. Pemanggilan Gateway mandiri memakai kontrak estimasi dan rekonsiliasi yang sama dengan ledger lokalnya.

| Nilai | Makna |
| --- | --- |
| Estimasi | Panjang payload UTF-8, margin tetap 64 token, dan batas output yang diminta |
| Reservasi | Estimasi ditambah headroom profil; seluruhnya dihitung terhadap batas keras |
| Pelaporan | Token dan biaya yang dikembalikan provider. Nilai kosong menandakan data tidak tersedia |
| Pembebanan | Total valid jika tersedia, atau kapasitas yang ditahan saat hasil belum pasti |
| Reasoning | Rincian dari completion jika tersedia. Jika valid, rincian ini sudah termasuk dalam total |

Default **Save & Connect** untuk headroom adalah 512 token. Profil lama tanpa field `reservation_headroom_tokens` memakai nol. Sesuaikan nilainya dalam Advanced Settings dengan kapasitas yang disetujui. Overhead internal gateway mungkin meliputi system prompt tambahan, pemilihan route, fallback, atau percobaan ulang. Batas aplikasi berlaku pada panggilan ke provider dan data penggunaan yang dilaporkan. Aktivitas upstream tersembunyi memerlukan audit terpisah di gateway.

Token yang diketahui dibebankan secara atomik. Respons yang melampaui reservasi tetap dibukukan sebesar penggunaan yang diketahui, diblokir untuk Council, dan menghentikan permintaan berikutnya. Metadata tidak valid juga menghentikan jalur. Timeout, putusnya worker, atau metadata yang tidak tersedia mempertahankan reservasi konservatif. Biaya nol eksplisit ditampilkan sebagai nol. Saat biaya tidak dilaporkan, ledger mempertahankan batas biaya yang sudah ditahan. Permintaan identik yang sudah tercatat tidak dikirim ulang.

Timeout profil adalah 1–60 detik. Broker Terminal membatasi transport dengan waktu sesi yang masih tersedia, termasuk setelah resume. Supervisor tetap dapat membatalkan job selama permintaan aktif. Respons valid yang tiba setelah batas penyampaian tetap dapat direkonsiliasi bila bytes lengkap mencapai broker. Hasil tersebut tidak diteruskan ke Council. Jika koneksi sudah putus sebelum usage diterima, reservasi dipertahankan dan baris penggunaan terlambat pada router diperiksa secara terpisah.

Diagnostik menampilkan route, ID respons, latensi, status akuntansi, dan sisa budget. Kredensial sesi tinggal dalam memori supervisor. Mode berbayar tetap membutuhkan otorisasi dan harga eksplisit. Status discovery, keberhasilan mock, dan penerimaan provider eksternal merupakan tiga bukti yang berbeda.

Profil Terminal baru memakai 1.024 output token untuk opini Council dan 2.048 untuk proposal terstruktur. UI menerima bilangan bulat 1–16.384, dibatasi lagi oleh budget token profil, dengan batas proposal minimal sebesar batas opini. Profil lama yang belum mengisi batas proposal memakai batas opini yang tersimpan. Parameter default `max_tokens` dipakai untuk 9Router dan gateway yang mendukungnya. Profil dapat memilih `max_completion_tokens` jika itu parameter yang diwajibkan gateway. Setiap permintaan mengirim tepat satu parameter batas. Batas completion mencakup reasoning bila gateway menghitungnya sebagai bagian completion.

| Kategori | Kondisi |
| --- | --- |
| `response_truncated` | Gateway mengirim finish reason `length` |
| `response_missing_content` | Respons dengan finish reason `stop` tanpa teks konten |
| `response_malformed_json` | JSON envelope atau konten gagal diparse secara ketat |
| `response_invalid_schema` | Bentuk envelope, opini, keputusan, atau proposal melanggar kontrak |
| `response_unexpected_model` | Identitas model tidak cocok dengan route atau alias yang disetujui |
| `response_unsupported_finish_reason` | Finish reason selain `stop` atau `length`, termasuk yang absen |

Kategori memuat label tetap. Isi respons, reasoning mentah, dan ID model yang ditolak tidak dimasukkan ke diagnostik. Usage yang valid tetap dibukukan saat validasi isi gagal. Finish reason `length` cukup untuk menolak respons meskipun potongan JSON kebetulan valid. Jika `stop` disertakan bersama JSON yang rusak, kategori mengikuti bukti yang tersedia dari gateway.

### Kontrak ChallengerProposer

Provider mengembalikan satu objek JSON dengan tepat tiga field. ID kandidat dan bukti dicocokkan dengan daftar untuk siklus berjalan. `reasoning` wajib berupa alasan riset 1–30 kata dan maksimal 160 karakter. Contoh berikut valid bila `c1` dan `e1` tersedia.

```json
{"candidate_id":"c1","evidence_ids":["e1"],"reasoning":"Jumlah observasi mendukung pengujian perubahan waktu masuk pada fixture pengembangan."}
```

Server memakai kandidat yang dipilih provider, menghubungkan sitasi pendek ke referensi terverifikasi, dan membentuk field teknis dari template Orchestrator. Alasan AI disimpan apa adanya dan terpisah dari hipotesis teknis. Respons schema invalid mencatat satu pasangan field dan jenis kesalahan dari kontrak. Field asing dicatat dengan path tetap `proposal` agar nama field dari provider tidak terpublikasi. Tidak ada koersi tipe, ekstraksi JSON dari markdown, pemilihan kandidat cadangan, atau pengisian alasan kosong. Field dan kategori ditampilkan di Terminal dan juga tersimpan di trace Council.
