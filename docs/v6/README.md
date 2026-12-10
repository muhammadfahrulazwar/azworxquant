# V6.1 Research Preview — documentation

## Active V6.3 engineering review

See the [V6.3 review index](reports/V6_3_REVIEW_INDEX.md) for the partial branch, implementation commits, finding register, CI evidence and unresolved decisions. It does not supersede the historical admission restrictions or indicate final acceptance.

The integrated V6.1 platform is described in the [root README](../../README.md) and [current project state](../../PROJECT_STATE.md). The current full verification procedure is [Mission 27](MISSION_27_RUNBOOK.md); [Mission 22B](MISSION_22B_RUNBOOK.md) describes the external gateway. Real-provider acceptance and historical admission remain open/blocked respectively. The kickoff material below is historical, not the current application readiness status.

## Historical kickoff (candidate, not approved)

Python 3.13 Linux x86_64; separate engine evaluation venv. Run offline importer tests with python -m unittest discover -s tests -p test_v6_quotes.py -v. Candidate CI downloads the stable wheel with published SHA-256, records resolved transitive wheel hashes and pip check, then exercises Nautilus offline. The engine is not a default V5 dependency. Do not treat an untested adapter or a fixture as a working backtest. Real data remains blocked: HistData FAQ lists XAU/USD, Generic ASCII ticks have timestamp,bid,ask,volume (fixed EST UTC-05 without DST); retention/rights, feed spec and access not independently approved. No data fetched. Owner must supply an authorized file and document terms/source/spec before any real import. Fixture only, no broker calendar or economic claims.

Nautilus license: https://github.com/nautechsystems/nautilus_trader/blob/27a8e54e7ac3c57d6cbf8891f0283dfbaee97317/LICENSE (LGPL v3; package metadata LGPL-3.0-or-later). No upstream source mirrored. Keep notices with any reference checkout; audit embedded native dependencies and redistribution requirements before any distribution. The upstream quickstart uses synthetic bars; for a safety-constrained isolated diagnostic, the CI adapts it to CASH/long-flat and logs the modification. The original FX quote example uses TrueFX sample and margin; not run without rights/scope clearance. No real quotes in this branch.

## Mission 01 — Backtest fixture S0 dan S1

Lingkungan yang diuji untuk Mission 01 adalah Linux x86_64 CPython 3.12. Gunakan venv khusus. Dependensi V5 dan cara menjalankan regresinya tetap mengikuti workflow Foundation.

```bash
python -m venv .venv-v6
p=.venv-v6/bin/python
"$p" -m pip download --only-binary=:all: --no-deps --require-hashes -r requirements-v6-engine-candidate.txt -d /tmp/aq-v6-wheels
"$p" -m pip download --only-binary=:all: /tmp/aq-v6-wheels/nautilus_trader-*.whl -d /tmp/aq-v6-wheels
"$p" -m pip install --no-index --find-links /tmp/aq-v6-wheels nautilus_trader==1.231.0
"$p" -m pip check
AQ_REQUIRE_V6_ENGINE=1 "$p" -m unittest discover -s tests -p 'test_v6_*.py' -v
AQ_MODE=paper "$p" -m azworxquant.v6.smoke
AQ_MODE=paper "$p" -m azworxquant.v6.backtest
```

Perintah backtest memakai fixture yang tersimpan di repositori dan menulis ringkasan JSON beserta SHA-256 replay untuk setiap strategi. S0 memegang kas. S1 memakai crossover EMA(2, 4) M1 dengan konteks M5/M15 tertutup. Pencocokan order, posisi dan kas menggunakan NautilusTrader. Biaya dan batas risiko merupakan asumsi eksperimen untuk satu sesi sintetis. Lihat [laporan Mission 01](../reports/AZWORXQUANT_V6_MISSION_01_IMPLEMENTATION_REPORT.md) untuk hasil dan batas validasi.
