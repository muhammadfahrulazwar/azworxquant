# Continuation 08 — software correctness (11 Desember 2026)

Mulai 85269873fa771ac1ea55c48d4bba5f8c3d5fea00. Candidate b678ebe70fb8fb971899ace78c789f47e9658a4d. Empat commit: ad56b9cc0a982f4973ee56b3475e19483e5ff475 (metadata diagnostik), 83e301e592852d946fdbbfa468a6cdd82aec9100 (synthetic storage dan invalid UTF-8), 307ba829a9206c60cc972862825dfcb571dd1a94 (extended installed checks), b678ebe70fb8fb971899ace78c789f47e9658a4d (snapshot SQL count). Tidak mengubah strategi/akuntansi, tidak membuka admission. Baseline Foundation 17/17. Git transport lokal DNS gagal; CPython 3.13.5 Linux, FastAPI/Uvicorn tersedia, Hypothesis/Pyrefly tidak tersedia; tidak mengklaim full checkout test.

V62-06: 51 synthetic record, 50 returned, legacy factor tetap; metadata scope/undefined eksplisit. SQL window count dan row limit satu snapshot, uji SQL terisolasi 51/50 lulus. V62-07: kategori fixed storage_error/invalid_value/timeout/operation_error, tanpa raw exception; last_error lama tetap. V62-09: settings_state, external_authorized dan broker_configured terpisah, legacy external_inference tetap false. Ketiga tes diagnostic PASS job 149682307886 Linux 3.13 (ad56b9c), 559 run, 16 skip, 0 error. Final candidate tetap perlu matriks sendiri. V62-08: account_state.starting_balance authoritative; SettingsUpdate.starting_balance preference/connector presentation, reset eksplisit; EngineConfig default untuk akun baru, risk nested dan ceilings authority; tidak menyelaraskan saldo otomatis atau mengubah semantik. Residual D01.

5.3: python -m tools.verify_synthetic_storage di harness lokal dengan job_database.py blob 6509946700a4177b313ece38c4018d809e262808; tool blob bc2a902bb28a690e8915b28e906a8ecf5adadcc7. Seed 63, 100/1000/10000 record ×2; enam integrity_check ok, digest per ukuran identik. Peak Python allocation maksimum 2371931 bytes, durasi maksimum 0.077568 s; bukan total RSS/kapasitas aplikasi atau metrik investasi. Lima count invalid ditolak lokal. Tidak ada data market. 5.2: inventaris definisi/default di source dan konfigurasi contoh, blob SHA bukan SHA256 receipt; tidak mengubah nilai. Versi package 0.1.0, Python >=3.12,<3.15, setuptools 84.2.1; versi Terminal historis 6.1-m20 dipertahankan.

D07: negative invalid UTF-8 ditambah; duplicate/nonfinite, backup/candidate, interrupted process, owner lock dan restart coverage C07 dipertahankan. Continuous quarantine proses sehat dan power-loss belum verified. SQLite: job_connection serialisasi same-process/RO query_only/trusted_schema OFF; orchestrator session_owner timeout=0 sengaja fail-fast, checkpoint DB terpisah; PaperTradingEngine timeout=10 tidak diubah; immutable artifact reader mode=ro&immutable=1 dan menolak sidecar. Tidak menerapkan blanket WAL/timeout. Extended installed check menggunakan audit hook offline, macro/dataset synthetic, protected resource rejection, graceful lifespan tanpa worker job dan ownership release. Belum mengklaim final CI lulus.

Pyrefly NOT_RUN: tidak ada pin/hash yang disetujui dalam tree lock yang diperiksa, module/executable lokal absent. Proposed dependency review only: https://pypi.org/project/pyrefly/ dan https://pyrefly.org/en/docs/installation/; publisher Meta, MIT, Python >=3.8 menurut metadata yang dapat dibaca; pilih versi exact dan wheel Linux/Windows yang disetujui, review provenance/attestation, hashes dan advisory, lalu isolated env dan pyrefly --version; pyrefly check --summarize-errors. Tidak menginstal atau menyatakan versi approved. RiskPolicy init=False default 4 tetap. Historical flakes tidak dianggap closed.

## Configuration provenance (Git blob identity)

| Path | SHA |
|---|---|
| azworxquant/paper.toml | 9252b6e06512ea87b277731dbb86135a95af15dd |
| azworxquant/v6/autonomous_runner.py | 13cbd8ba7ffa72dec7c93c9ef227c0a2d13f3259 |
| azworxquant/v6/backtest.py | eb3355f84a6993ecf51f274227d680ebfee2a38c |
| azworxquant/v6/paper_engine.py | 933896e4ec554f522339e47547708db09fa8776a |
| azworxquant/v6/runtime.py | 7704bda0df67d77d07700c9ce5380ae25b595349 |
| azworxquant/v6/scalping.py | 5fe80adcf7fc05205a1b33f1f59b1bd048f12b15 |
| azworxquant/v6/settings_recovery.py | f3ed76b8f27a7354958abafea80fe5caa3de1068 |
| azworxquant/v6/settings_storage.py | 4dd77b362ceaed60792c2abbc7ced70a47cd4552 |
| azworxquant/v6/strategy_lab.py | de728803f822d3104b0fae8ed13b2969f6b6ed54 |
| azworxquant/v6/terminal_trading.py | 91f633de9dcedd81b7fe6b4430345ef6acf4b8aa |
| configs/ai_gateway.example.json | 8c4d10838e688ccff80b3f5df8bcbd6c6817db7f |
| configs/ai_provider.example.json | 671771abda872d253ab48e7358f1a1f53a19255e |
| configs/forecast_gateway.example.json | 7883619c70485308720a5f8a5e84a7581de4239e |
| configs/macro_providers.example.json | 9f95b2cef8fcb8d207d933b0c7f57b7e647f3e73 |
| configs/paper.toml | 9252b6e06512ea87b277731dbb86135a95af15dd |
| configs/research_gateway.mock.json | 9b5cf9912e0d9fbc8ac69d27374f142fa5d0e4b2 |
| pyproject.toml | 5a5ccf363cc1a9458ed852d22619e382676ef49b |
| requirements-phase02-candidate.txt | 6ad1fd9d3efd11a4785f80517732aa89e933126f |
| requirements-v6-analytics.txt | 903f1645cb5e66ddaedb943e4cae342565708fa2 |
| requirements-v6-browser.txt | fd157f488a604bf91f28e805d9bdb27dfa4831bf |
| requirements-v6-ccxt.lock.txt | 281aa203625f833661280bd6d74dce0d99d20024 |
| requirements-v6-engine-candidate.txt | dd39c3c3ba3bb32b00008ef80884eb67c6082d11 |
| requirements-v6-intelligence.txt | 0b82b78aa3de919e293db9bc9493f6136ea09405 |
| requirements-v6-macro.lock.txt | 85ca6cbfc52a78a47d5950b7a9ed2a2d280d32d6 |
| requirements-v6-mt5-windows-cp313.txt | b0bb73e4e298dc90cee58262ef5a12668c9b6dd6 |
| requirements-v6-prediction.lock.txt | 5671542acff4adbfd9651a21dbea68019c631634 |
| requirements-v6-prediction.txt | 26e4c409555802cc795be117cb17b09e9b1c2a11 |
| requirements-v6-rc10.txt | 10fc413329a581869c0ad71826cd46478667a259 |
| requirements-v6-terminal.txt | 4445a4f33a618115353a057c922825c73f1b5c0c |
