# ADR 0005 — Eksperimen strategi sintetis terbatas

**Status** · Diadopsi untuk riset sintetis lokal.

Factory lab memakai agregator candle, sinyal EMA S1 dan BOS/CHoCH S2 yang sudah dipakai jalur native, serta `RiskPolicy` yang sama. Jalur Terminal lama tetap memakai profil referensi lama. Profil eksperimen `stdlib-reference-lab-v1` memilih kebijakan fill yang sama untuk seluruh strategi dalam satu skenario agar pembandingan adil. NautilusTrader tetap kandidat engine native yang sudah ada.

## Kausalitas dan validasi

Empat sesi quote bid/ask dihasilkan dari resep yang di-hash. Tiga fold memakai training yang bertambah dan validasi pada sesi berikutnya. Satu eksperimen training per setting dijalankan atas sesi development tambahan. Skor kumulatif memilih lookback dan dip sebelum bar validasi dibaca oleh strategi. Setting seri ditentukan oleh net PnL training terbesar, lalu setting numerik lebih kecil saat seri. Replikasi memberi sesi pengujian sebelumnya status development hanya jika sesi tersebut sudah selesai dan mendahului fold baru. Hasil validasi skenario tidak dipakai sebagai input skor. Tidak ada label forward atau fit normalisasi. Window return dan rata-rata direset saat ada gap atau bar terlambat. Satu menit embargo minimum dan reset posisi, indikator serta risiko memisahkan sesi. Batas holdout disegel dalam manifest resep dan tidak ada payload quote holdout yang tersedia di lab.

Candle dan fitur hanya tersedia saat quote menutup bar. Entry/exit yang dicetuskan di quote tersebut menunggu quote berikutnya yang mencapai latency. Entry kedaluwarsa sesuai TTL. Feeds merepresentasikan tingkat bid/ask kuotasi, tanpa jaminan kedalaman, kapasitas, market impact atau tick real. Spread midpoint dan slippage dicatat sebagai komponen biaya. Gross closed PnL adalah selisih harga fill sebelum komisi, sehingga sudah mencerminkan spread dan slippage. Net PnL menyertakan biaya dan posisi terbuka dimark pada bid dikurangi perkiraan slippage dan fee penutupan. Turnover menjumlahkan nominal fill, exposure memakai fraksi quote. Win rate dan profit factor yang tidak terdefinisi bernilai null. Tidak ada annualisasi atau klaim return pasar nyata.

## Batas operasi dan integritas

Konfigurasi allowlist membatasi grid hingga tiga kombinasi, 96 replay, satu worker, 1–30 detik dan 128–512 MiB. Linux memakai batas address space worker. Sistem tanpa modul resource tetap memiliki batas jumlah kerja dan wall clock, dengan flag batas memori tidak ditegakkan. SQLite menerbitkan batch dengan digest manifest, run ID per trial dan seal payload/telemetry. Waktu eksekusi dikecualikan dari identitas hasil numerik. Pengujian mengulang batch dan menguji penolakan record yang berubah. Seal mendeteksi perubahan lokal dibanding digest yang tersimpan.

Council menerima run ID dan ringkasan development yang sudah diverifikasi. Pembatas proposal hanya meneruskan konfigurasi numerik/enum. Teks dugaan, kriteria dan kegagalan disimpan sebagai penelitian. Batch browser selalu diminta operator melalui API yang sudah terautentikasi. Review mock lokal menguji kontrak proposal dan tidak menjalankan konfigurasi otomatis. Gateway live, key, model budget dan batas origin yang sudah ada tidak digunakan oleh lab. Museum of Failures dan graph berasal dari episodic memory yang sama.

Polars/DuckDB tetap sidecar komponen tick besar. Empat sesi 256 quote masing-masing cukup kecil untuk jalur stdlib. Forecast dan macro belum memiliki seri berizin yang selaras dengan sesi ini. Pemakaian macro perlu pub-time/vintage dan pemakaian forecast perlu timestamp origin/availability serta outcome yang sudah resolved. [Inventaris](MISSION_20_FRAMEWORK_INVENTORY.md) · [Runbook](MISSION_20_RUNBOOK.md)
