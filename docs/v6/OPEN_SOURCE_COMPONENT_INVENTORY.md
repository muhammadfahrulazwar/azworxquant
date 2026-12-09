# Inventaris komponen upstream V6.1


## Matriks integrasi V6.1 (Mission 28)

Status ini mengikuti jalur kode yang dapat dijalankan. Entri revisi di bawah mempertahankan hasil inventaris awal.

| Komponen | Status saat ini | Jalur atau hasil evaluasi |
| --- | --- | --- |
| NautilusTrader V1 | Integrasi executable terisolasi | Adapter XAU/USD sintetis dan quickstart FX CASH/long-flat pada CI kandidat. Referensi mesin utama. |
| NautilusTrader V2 RC10 | Kandidat riset terisolasi | Wheel referensi untuk paritas dan recovery sintetis. Admisi historis memerlukan build native yang telah ditinjau dan lolos batas usia publikasi. |
| Chronos-Bolt Tiny | Integrasi executable terisolasi | Inference CPU offline, artefak tersegel, pembandingan pada 57 origin XAU/USD sintetis. |
| DuckDB, Polars, SQLite, NetworkX | Integrasi executable | Analitik sidecar, arsip dan recovery, serta graf memori terverifikasi. |
| Smart Money Concepts | Adaptasi | Observasi struktur kausal dengan konfirmasi bar tertutup dan pengujian prefix. |
| Lightweight Charts, FastAPI | Integrasi executable | Terminal loopback dan grafik dengan bundle dan lisensi yang diverifikasi. |
| RD-Agent | Adaptasi pola dan contoh komponen offline | Metode upstream untuk menghentikan atau meneruskan generator evaluasi dijalankan dengan fixture. Orchestrator lokal memakai umpan balik development terverifikasi untuk proposal dan ringkasan evaluator berikutnya. |
| TradingAgents | Adaptasi pola dan contoh komponen offline | Fungsi upstream menghasilkan kunci berbeda antar sesi/peran. Council mengikat sidik konteks pada sesi, siklus, dan peran. |
| Vibe-Trading | Contoh komponen offline; referensi | Guard upstream menerima seri settlement USD dan menolak USD/USDT dengan resolver fixture. Simulator tetap satu instrumen per batch. |
| Kronos Mini | Kandidat executable terisolasi | Adaptor benchmark kausal dengan proxy OHLC sintetis, tanpa volume pasar. Tiga horizon selesai; MAE di atas last close pada ketiganya. |
| TimesFM 2.5 | Kandidat executable terisolasi | Adaptor CPU univariat dengan checkpoint terpin. MAE lebih rendah dari last close pada tiga horizon sintetis sepadan. |
| TimesFM 3 | Ditunda | Perlu artefak bobot dan runtime lokal yang dapat diverifikasi. |
| OpenBB | Adaptasi read-only | Ekspor BLS yang mengikuti kontrak SeriesData, dengan cutoff dan vintage terpisah. Transformasi BLS OpenBB menerima dan memfilter hasil fixture. |
| CCXT | Adaptasi read-only | Fixture exchangeInfo menghasilkan tick, step dan batas notional yang sama dengan parser paket CCXT 4.5.96 terisolasi. Import dan tampilan memakai snapshot lokal tersegel. |
| Qlib | Adaptasi riset | Fungsi rank IC upstream cocok dengan diagnostik lokal pada fixture ties dan prediksi konstan. Forecasting Lab menampilkan korelasi per skenario dari jurnal tersegel. |
| Binance Vision | Ditunda untuk akuisisi | Importer sudah tersedia. Akuisisi menunggu bukti kelayakan dan hak retensi. |
| Freqtrade, FinRL, FinRobot, Hummingbot, HftBacktest, OpenMausBot, Hermes, Graphify, Flowsurface | Ditunda | Belum ada kebutuhan yang telah diverifikasi untuk mengganti jalur simulasi, Council, atau memori dengan runtime tambahan. |


Kajian terfokus pada jalur sumber yang tercantum dan manifest tingkat atas. SHA mengacu pada checkout referensi. Label lisensi berasal dari metadata GitHub dan berkas lisensi untuk ditinjau pada revisi ini. Hak data dan bobot memerlukan verifikasi terpisah.

## Indodax

Spesifikasi HTTP, tanpa implementasi engine. Referensi V5; provider inaktif.

- Revisi `8d1b4097933ba793af841d849bf7d9c51f009e9d` di `/workspace/upstreams/data/indodax-official-api-docs`. [indodax-official-api-docs](https://github.com/btcid/indodax-official-api-docs/tree/8d1b4097933ba793af841d849bf7d9c51f009e9d)
- Lisensi metadata `belum tercantum`. Berkas lisensi/notice `tidak ditemukan di root`. Manifest `tidak ditemukan di root`.
- `Public-RestAPI.md`. [Berkas sumber](https://github.com/btcid/indodax-official-api-docs/blob/8d1b4097933ba793af841d849bf7d9c51f009e9d/Public-RestAPI.md)
- Keputusan **REFERENCE ONLY**.

## CCXT

Abstraksi Exchange dan implementasi per bursa. Tumpang tindih dengan batas provider V5; pisahkan data publik dari kemampuan order saat perluasan.

- Revisi `cd8f0d53209ccdce049e9025d6bab1c83db395b4` di `/workspace/upstreams/data/ccxt`. [ccxt](https://github.com/ccxt/ccxt/tree/cd8f0d53209ccdce049e9025d6bab1c83db395b4)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE.txt`. Manifest `package-lock.json, package.json, pyproject.toml`.
- `python/ccxt/base/exchange.py` memuat `json_dumps, json_dumps, BaseExchange, __init__, __del__, __repr__, __str__, init_throttler`. [Berkas sumber](https://github.com/ccxt/ccxt/blob/cd8f0d53209ccdce049e9025d6bab1c83db395b4/python/ccxt/base/exchange.py)
- `python/ccxt/binance.py` memuat `binance, describe, is_inverse, is_linear, set_sandbox_mode, create_expired_option_market, market, safe_market`. [Berkas sumber](https://github.com/ccxt/ccxt/blob/cd8f0d53209ccdce049e9025d6bab1c83db395b4/python/ccxt/binance.py)
- Keputusan **DEFER**.

## NautilusTrader

BacktestEngine, venue simulasi, FillModel dan biaya meneruskan baseline sintetis. Status kandidat terbatas karena dependensi.

- Revisi `27a8e54e7ac3c57d6cbf8891f0283dfbaee97317` di `/workspace/upstreams/engine/nautilus_trader`. [nautilus_trader](https://github.com/nautechsystems/nautilus_trader/tree/27a8e54e7ac3c57d6cbf8891f0283dfbaee97317)
- Lisensi metadata `LGPL-3.0`. Berkas lisensi/notice `LICENSE`. Manifest `Cargo.toml, Makefile, pyproject.toml`.
- `nautilus_trader/backtest/engine.pyx` memuat `BacktestEngine, __init__, __del__, trader_id, machine_id, instance_id, kernel, logger`. [Berkas sumber](https://github.com/nautechsystems/nautilus_trader/blob/27a8e54e7ac3c57d6cbf8891f0283dfbaee97317/nautilus_trader/backtest/engine.pyx)
- `nautilus_trader/backtest/models/fill.pyx` memuat `FillModel, __init__, BestPriceFillModel, OneTickSlippageFillModel, TwoTierFillModel, ProbabilisticFillModel, SizeAwareFillModel, LimitOrderPartialFillModel`. [Berkas sumber](https://github.com/nautechsystems/nautilus_trader/blob/27a8e54e7ac3c57d6cbf8891f0283dfbaee97317/nautilus_trader/backtest/models/fill.pyx)
- `nautilus_trader/backtest/models/fee.pyx` memuat `FeeModel, MakerTakerFeeModel, __init__, FixedFeeModel, __init__, PerContractFeeModel, __init__`. [Berkas sumber](https://github.com/nautechsystems/nautilus_trader/blob/27a8e54e7ac3c57d6cbf8891f0283dfbaee97317/nautilus_trader/backtest/models/fee.pyx)
- Keputusan **ADOPT AS DEPENDENCY**.

## Lightweight Charts

Pabrik dan API chart browser TypeScript untuk UI lokal; cek NOTICE/atribusi sebelum distribusi.

- Revisi `5d84360515191a2ca12df9f847b386433b2f88c3` di `/workspace/upstreams/ui/lightweight-charts`. [lightweight-charts](https://github.com/tradingview/lightweight-charts/tree/5d84360515191a2ca12df9f847b386433b2f88c3)
- Lisensi metadata `Apache-2.0`. Berkas lisensi/notice `LICENSE, NOTICE`. Manifest `package.json`.
- `src/api/create-chart.ts` memuat `fetchHtmlElement, createChartEx, createChart, defaultHorzScaleBehavior`. [Berkas sumber](https://github.com/tradingview/lightweight-charts/blob/5d84360515191a2ca12df9f847b386433b2f88c3/src/api/create-chart.ts)
- `src/api/chart-api.ts` memuat `ChartApi`. [Berkas sumber](https://github.com/tradingview/lightweight-charts/blob/5d84360515191a2ca12df9f847b386433b2f88c3/src/api/chart-api.ts)
- Keputusan **DEFER**.

## Freqtrade

Backtesting dan IStrategy untuk pembanding riset kripto. Engine, strategi, data exchange dan dependensi Python terpisah; GPL.

- Revisi `ee42187fb0dba8ba1972df298b256976ea3c5310` di `/workspace/upstreams/engine/freqtrade`. [freqtrade](https://github.com/freqtrade/freqtrade/tree/ee42187fb0dba8ba1972df298b256976ea3c5310)
- Lisensi metadata `GPL-3.0`. Berkas lisensi/notice `LICENSE`. Manifest `pyproject.toml, requirements-dev.txt, requirements-freqai-rl.txt, requirements-freqai.txt, requirements-hyperopt.txt, requirements-plot.txt, requirements.txt`.
- `freqtrade/optimize/backtesting.py` memuat `Backtesting, __init__, _validate_pairlists_for_backtesting, log_once, set_fee, cleanup, init_backtest_detail, init_backtest`. [Berkas sumber](https://github.com/freqtrade/freqtrade/blob/ee42187fb0dba8ba1972df298b256976ea3c5310/freqtrade/optimize/backtesting.py)
- `freqtrade/strategy/interface.py` memuat `IStrategy, __init__, load_freqAI_model, DummyClass, start, shutdown, ft_bot_start, ft_bot_cleanup`. [Berkas sumber](https://github.com/freqtrade/freqtrade/blob/ee42187fb0dba8ba1972df298b256976ea3c5310/freqtrade/strategy/interface.py)
- Keputusan **STANDALONE SERVICE**.

## Qlib

Exchange dan strategi berbasis sinyal untuk eksperimen; asumsi data dan penilaian portofolio berbeda.

- Revisi `8a165037314818e6d6b93dc165841e5582063a74` di `/workspace/upstreams/research/qlib`. [qlib](https://github.com/microsoft/qlib/tree/8a165037314818e6d6b93dc165841e5582063a74)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE`. Manifest `Makefile, package-lock.json, package.json, pyproject.toml, setup.py`.
- `qlib/backtest/exchange.py` memuat `Exchange, __init__, get_quote_from_qlib, _get_limit_type, _update_limit, _get_vol_limit, check_stock_limit, check_stock_suspended`. [Berkas sumber](https://github.com/microsoft/qlib/blob/8a165037314818e6d6b93dc165841e5582063a74/qlib/backtest/exchange.py)
- `qlib/contrib/strategy/signal_strategy.py` memuat `BaseSignalStrategy, __init__, get_risk_degree, TopkDropoutStrategy, __init__, generate_trade_decision, get_first_n, get_last_n`. [Berkas sumber](https://github.com/microsoft/qlib/blob/8a165037314818e6d6b93dc165841e5582063a74/qlib/contrib/strategy/signal_strategy.py)
- Keputusan **STANDALONE SERVICE**.

## Vibe-Trading

Komposisi backtest dan API agen; permukaan layanan dan konektor lebih luas dari replay lokal.

- Revisi `9aeed407cff2bce20b30c926843d79d447716eb6` di `/workspace/upstreams/agents/Vibe-Trading`. [Vibe-Trading](https://github.com/HKUDS/Vibe-Trading/tree/9aeed407cff2bce20b30c926843d79d447716eb6)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE, NOTICE`. Manifest `pyproject.toml, requirements-channels-lock.txt, requirements-lock.txt`.
- `agent/backtest/engines/composite.py` memuat `_build_rule_engines, _reject_mixed_currency, CompositeEngine, __init__, run_backtest, _engine_diagnostics, _rule_for, _write_artifacts`. [Berkas sumber](https://github.com/HKUDS/Vibe-Trading/blob/9aeed407cff2bce20b30c926843d79d447716eb6/agent/backtest/engines/composite.py)
- `agent/api_server.py` memuat `_run_startup_preflight, _lifespan, serve_main`. [Berkas sumber](https://github.com/HKUDS/Vibe-Trading/blob/9aeed407cff2bce20b30c926843d79d447716eb6/agent/api_server.py)
- Keputusan **REFERENCE ONLY**.

## Hummingbot

Konektor bursa dan lifecycle strategi Cython; ada jalur koneksi dan order. Tidak dibutuhkan untuk tick sintetis.

- Revisi `3351adad0a09f6a57a202219d3e52fe794672421` di `/workspace/upstreams/execution/hummingbot`. [hummingbot](https://github.com/hummingbot/hummingbot/tree/3351adad0a09f6a57a202219d3e52fe794672421)
- Lisensi metadata `Apache-2.0`. Berkas lisensi/notice `LICENSE`. Manifest `Makefile, pyproject.toml, setup.py`.
- `hummingbot/connector/exchange/binance/binance_exchange.py` memuat `BinanceExchange, __init__, binance_order_type, to_hb_order_type, authenticator, name, rate_limits_rules, domain`. [Berkas sumber](https://github.com/hummingbot/hummingbot/blob/3351adad0a09f6a57a202219d3e52fe794672421/hummingbot/connector/exchange/binance/binance_exchange.py)
- `hummingbot/strategy/strategy_base.pyx` memuat `BaseStrategyEventListener, __init__, BuyOrderCompletedListener, SellOrderCompletedListener, FundingPaymentCompletedListener, PositionModeChangeSuccessListener, PositionModeChangeFailureListener, OrderFilledListener`. [Berkas sumber](https://github.com/hummingbot/hummingbot/blob/3351adad0a09f6a57a202219d3e52fe794672421/hummingbot/strategy/strategy_base.pyx)
- Keputusan **DEFER**.

## Kronos

Predictor/tokenizer OHLCV dan model Torch. Perlu evaluasi bobot, normalisasi, dan data terpisah.

- Revisi `67b630e67f6a18c9e9be918d9b4337c960db1e9a` di `/workspace/upstreams/model/Kronos`. [Kronos](https://github.com/shiyu-coder/Kronos/tree/67b630e67f6a18c9e9be918d9b4337c960db1e9a)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE`. Manifest `requirements.txt`.
- `model/kronos.py` memuat `KronosTokenizer, __init__, forward, indices_to_bits, encode, decode, Kronos, __init__`. [Berkas sumber](https://github.com/shiyu-coder/Kronos/blob/67b630e67f6a18c9e9be918d9b4337c960db1e9a/model/kronos.py)
- `model/module.py` memuat `DifferentiableEntropyFunction, forward, backward, codebook_entropy, BinarySphericalQuantizer, __init__, quantize, forward`. [Berkas sumber](https://github.com/shiyu-coder/Kronos/blob/67b630e67f6a18c9e9be918d9b4337c960db1e9a/model/module.py)
- Keputusan **DEFER**.

## FinRobot

Konfigurasi peran riset di AutoGen; evaluasi hasil dan batas alat bila dibawa ke lab independen.

- Revisi `27c21a27fc38b3c15adf912a76e3188310c812ae` di `/workspace/upstreams/agents/FinRobot`. [FinRobot](https://github.com/AI4Finance-Foundation/FinRobot/tree/27c21a27fc38b3c15adf912a76e3188310c812ae)
- Lisensi metadata `Apache-2.0`. Berkas lisensi/notice `LICENSE, NOTICE`. Manifest `setup.py`.
- `finrobot_autogen/finrobot/agents/agent_library.py`. [Berkas sumber](https://github.com/AI4Finance-Foundation/FinRobot/blob/27c21a27fc38b3c15adf912a76e3188310c812ae/finrobot_autogen/finrobot/agents/agent_library.py)
- Keputusan **REFERENCE ONLY**.

## RD-Agent

Siklus proposal dan graph pengetahuan; eksekusi kandidat memerlukan isolasi dan evaluator tetap.

- Revisi `484776c211e4fbbeef03e0ec00d6bbee7362a4f4` di `/workspace/upstreams/research/RD-Agent`. [RD-Agent](https://github.com/microsoft/RD-Agent/tree/484776c211e4fbbeef03e0ec00d6bbee7362a4f4)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE`. Manifest `Makefile, pyproject.toml, requirements.txt`.
- `rdagent/core/evolving_agent.py` memuat `EvoAgent, __init__, multistep_evolve, RAGEvaluator, evaluate_iter, RAGEvoAgent, __init__, _get_overall_feedback`. [Berkas sumber](https://github.com/microsoft/RD-Agent/blob/484776c211e4fbbeef03e0ec00d6bbee7362a4f4/rdagent/core/evolving_agent.py)
- `rdagent/components/knowledge_management/graph.py` memuat `UndirectedNode, __init__, add_neighbor, remove_neighbor, get_neighbors, __str__, __repr__, Graph`. [Berkas sumber](https://github.com/microsoft/RD-Agent/blob/484776c211e4fbbeef03e0ec00d6bbee7362a4f4/rdagent/components/knowledge_management/graph.py)
- Keputusan **STANDALONE SERVICE**.

## TradingAgents

Loop agen TypeScript dan provider model. Pemanggilan model dan akses alat dipisah dari mesin risiko.

- Revisi `647ae8b7dde9571767a466cae08fe4290ef58f22` di `/workspace/upstreams/agents/TradingAgents`. [TradingAgents](https://github.com/TauricResearch/TradingAgents/tree/647ae8b7dde9571767a466cae08fe4290ef58f22)
- Lisensi metadata `Apache-2.0`. Berkas lisensi/notice `LICENSE`. Manifest `package-lock.json, package.json`.
- `src/agents/loop.ts` memuat `cacheKeyOf`. [Berkas sumber](https://github.com/TauricResearch/TradingAgents/blob/647ae8b7dde9571767a466cae08fe4290ef58f22/src/agents/loop.ts)
- `src/models/providers.ts` memuat `providerOf`. [Berkas sumber](https://github.com/TauricResearch/TradingAgents/blob/647ae8b7dde9571767a466cae08fe4290ef58f22/src/models/providers.ts)
- Keputusan **REFERENCE ONLY**.

## Condor

Perbandingan hasil dan spesifikasi workflow; skill lain mencakup operasi trading sehingga tidak diaktifkan.

- Revisi `2d8f563667eaa1dcadc7ed7848a29a10d095df54` di `/workspace/upstreams/agents/condor`. [condor](https://github.com/hummingbot/condor/tree/2d8f563667eaa1dcadc7ed7848a29a10d095df54)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE`. Manifest `Makefile, pyproject.toml`.
- `agents/_shared/routines/backtest_compare.py` memuat `Config, Run, label, _fmt_date, _usd, _pct, _num, _known_task_ids`. [Berkas sumber](https://github.com/hummingbot/condor/blob/2d8f563667eaa1dcadc7ed7848a29a10d095df54/agents/_shared/routines/backtest_compare.py)
- `agents/_shared/skills/backtest_flow/SKILL.md`. [Berkas sumber](https://github.com/hummingbot/condor/blob/2d8f563667eaa1dcadc7ed7848a29a10d095df54/agents/_shared/skills/backtest_flow/SKILL.md)
- Keputusan **REFERENCE ONLY**.

## FinRL

Lingkungan reward/aksi saham dan agen RL. Semantik fill dan reward tidak menggantikan engine fixture.

- Revisi `d08e638dc7cafd374a631d48573ad354b37687ad` di `/workspace/upstreams/model/FinRL`. [FinRL](https://github.com/AI4Finance-Foundation/FinRL/tree/d08e638dc7cafd374a631d48573ad354b37687ad)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE`. Manifest `pyproject.toml, requirements.txt, setup.py`.
- `finrl/meta/env_stock_trading/env_stocktrading.py` memuat `StockTradingEnv, __init__, _sell_stock, _do_sell_normal, _buy_stock, _do_buy, _make_plot, step`. [Berkas sumber](https://github.com/AI4Finance-Foundation/FinRL/blob/d08e638dc7cafd374a631d48573ad354b37687ad/finrl/meta/env_stock_trading/env_stocktrading.py)
- `finrl/agents/fasttd3/agent.py` memuat `_unbatch_infos, _unbatch_one, FastTD3, __init__, learn, _episode_seeds, _collect_actions, _update`. [Berkas sumber](https://github.com/AI4Finance-Foundation/FinRL/blob/d08e638dc7cafd374a631d48573ad354b37687ad/finrl/agents/fasttd3/agent.py)
- Keputusan **STANDALONE SERVICE**.

## Flowsurface

Panel indikator dan model data kline Rust; UI terpisah, biaya pemeliharaan desktop dan batas GPL.

- Revisi `2dc5669a1a6f74283fb7f0643e8f9552897fb3ed` di `/workspace/upstreams/ui/flowsurface`. [flowsurface](https://github.com/flowsurface-rs/flowsurface/tree/2dc5669a1a6f74283fb7f0643e8f9552897fb3ed)
- Lisensi metadata `GPL-3.0`. Berkas lisensi/notice `LICENSE`. Manifest `Cargo.toml`.
- `src/screen/dashboard/pane/content/kline/indicator_browser/catalog.rs` memuat `set_search, toggle_details, view, entry_view, entry_details`. [Berkas sumber](https://github.com/flowsurface-rs/flowsurface/blob/2dc5669a1a6f74283fb7f0643e8f9552897fb3ed/src/screen/dashboard/pane/content/kline/indicator_browser/catalog.rs)
- `data/src/chart/kline/chart_data.rs` memuat `needs_rebuild, new, base_ticker, selected_tickers, series, indicator_host, merge_indicator_host, remap_indicator_outputs`. [Berkas sumber](https://github.com/flowsurface-rs/flowsurface/blob/2dc5669a1a6f74283fb7f0643e8f9552897fb3ed/data/src/chart/kline/chart_data.rs)
- Keputusan **REFERENCE ONLY**.

## TimesFM 3

Implementasi forecaster Torch dan MLX di repo TimesFM; bobot dan hak penggunaan perlu audit tersendiri.

- Revisi `918df02c9d366b2145bc5876135fa2131d3ed2a6` di `/workspace/upstreams/model/timesfm`. [timesfm](https://github.com/google-research/timesfm/tree/918df02c9d366b2145bc5876135fa2131d3ed2a6)
- Lisensi metadata `Apache-2.0`. Berkas lisensi/notice `LICENSE`. Manifest `pyproject.toml, requirements.txt`.
- `src/timesfm3/torch/timesfm3_forecaster.py` memuat `_ModelConfig, ForecastOutput, try_gc, linear_interpolation, _znorm_stats, _is_nonnegative, _Query, context_length`. [Berkas sumber](https://github.com/google-research/timesfm/blob/918df02c9d366b2145bc5876135fa2131d3ed2a6/src/timesfm3/torch/timesfm3_forecaster.py)
- `src/timesfm3/mlx/timesfm3_forecaster.py` memuat `_znorm_stats, _znorm_rows, _ModelConfig, ForecastOutput, TimesFM3Forecaster, __init__, from_pretrained, _init_model`. [Berkas sumber](https://github.com/google-research/timesfm/blob/918df02c9d366b2145bc5876135fa2131d3ed2a6/src/timesfm3/mlx/timesfm3_forecaster.py)
- Keputusan **DEFER**.

## TimesFM 2.5

Produk/layanan/model eksternal atau identitas repo belum terverifikasi.

- Keputusan **DEFER**.

## OpenBB

Kontrak provider dan extension riset; audit hak tiap feed dan dependensi layanan sebelum integrasi.

- Revisi `97d575ea360144bafb71e986040f27f9df5d6cef` di `/workspace/upstreams/research/OpenBB`. [OpenBB](https://github.com/openbq-org/OpenBB/tree/97d575ea360144bafb71e986040f27f9df5d6cef)
- Lisensi metadata `NOASSERTION`. Berkas lisensi/notice `LICENSE`. Manifest `tidak ditemukan di root`.
- `openbb_platform/core/openbb_core/provider/abstract/provider.py` memuat `Provider, __init__`. [Berkas sumber](https://github.com/openbq-org/OpenBB/blob/97d575ea360144bafb71e986040f27f9df5d6cef/openbb_platform/core/openbb_core/provider/abstract/provider.py)
- Keputusan **REFERENCE ONLY**.

## Andra Markets

Produk/layanan/model eksternal atau identitas repo belum terverifikasi.

- Keputusan **DEFER**.

## FinGPT

Pipeline penyusunan data dan backtest prediksi; hak data/bobot dan batas split waktu belum diverifikasi.

- Revisi `791bac14167d301e9489d8ea4270c7452e5ff3ab` di `/workspace/upstreams/model/FinGPT`. [FinGPT](https://github.com/AI4Finance-Foundation/FinGPT/tree/791bac14167d301e9489d8ea4270c7452e5ff3ab)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE`. Manifest `requirements.txt, setup.py`.
- `fingpt/FinGPT_Forecaster/data_pipeline.py` memuat `main`. [Berkas sumber](https://github.com/AI4Finance-Foundation/FinGPT/blob/791bac14167d301e9489d8ea4270c7452e5ff3ab/fingpt/FinGPT_Forecaster/data_pipeline.py)
- `fingpt/FinGPT_Forecaster/backtest.py` memuat `load_prices, make_cases, make_prompt, parse_prediction, evaluate, load_predictor, predict, main`. [Berkas sumber](https://github.com/AI4Finance-Foundation/FinGPT/blob/791bac14167d301e9489d8ea4270c7452e5ff3ab/fingpt/FinGPT_Forecaster/backtest.py)
- Keputusan **DEFER**.

## LangAlpha

Graph orkestrasi dan chartkit; evaluasi sebagai alat riset terisolasi tanpa kemampuan eksekusi.

- Revisi `898575e9bf463e2648432f6b72040353fd9d8b38` di `/workspace/upstreams/agents/LangAlpha`. [LangAlpha](https://github.com/ginlix-ai/LangAlpha/tree/898575e9bf463e2648432f6b72040353fd9d8b38)
- Lisensi metadata `Apache-2.0`. Berkas lisensi/notice `LICENSE`. Manifest `Makefile, pyproject.toml`.
- `src/harness/agent/graph.py` memuat `fetch_user_data_counts, SessionProvider, get_or_create_session, build_agent_graph`. [Berkas sumber](https://github.com/ginlix-ai/LangAlpha/blob/898575e9bf463e2648432f6b72040353fd9d8b38/src/harness/agent/graph.py)
- `libs/chartkit/chartkit/chart.py` memuat `_ohlcv_lowercase, Chart, __init__, __repr__, _t, _point, _points, _on_bars`. [Berkas sumber](https://github.com/ginlix-ai/LangAlpha/blob/898575e9bf463e2648432f6b72040353fd9d8b38/libs/chartkit/chartkit/chart.py)
- Keputusan **REFERENCE ONLY**.

## ai-hedge-fund

Adapter LLM untuk sinyal dan TUI backtest; sumber model serta pasar terpisah dari simulator.

- Revisi `5c553b5222044f6a5527bd377b4104c50ee0ad28` di `/workspace/upstreams/agents/ai-hedge-fund`. [ai-hedge-fund](https://github.com/virattt/ai-hedge-fund/tree/5c553b5222044f6a5527bd377b4104c50ee0ad28)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE`. Manifest `Makefile, pyproject.toml`.
- `hedge_fund/signals/llm_agent.py` memuat `BuffettAgent, name, get_system_prompt, LLMAgent, __init__, predict, get_system_prompt, build_snapshot`. [Berkas sumber](https://github.com/virattt/ai-hedge-fund/blob/5c553b5222044f6a5527bd377b4104c50ee0ad28/hedge_fund/signals/llm_agent.py)
- `hedge_fund/tui/backtest.py` memuat `tape_rows, BacktestScreen, __init__, compose, on_mount, check_action, action_decisions, action_scorecard`. [Berkas sumber](https://github.com/virattt/ai-hedge-fund/blob/5c553b5222044f6a5527bd377b4104c50ee0ad28/hedge_fund/tui/backtest.py)
- Keputusan **REFERENCE ONLY**.

## Day Trader Skill

Artefak instruksi agen termasuk operasi broker; tidak cocok untuk runtime fixture.

- Revisi `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` di `/workspace/upstreams/agents/day-trader-skill`. [day-trader-skill](https://github.com/Jakeschincariol/day-trader-skill/tree/3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE`. Manifest `tidak ditemukan di root`.
- `trader-risk/SKILL.md`. [Berkas sumber](https://github.com/Jakeschincariol/day-trader-skill/blob/3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd/trader-risk/SKILL.md)
- `trader-broker/SKILL.md`. [Berkas sumber](https://github.com/Jakeschincariol/day-trader-skill/blob/3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd/trader-broker/SKILL.md)
- Keputusan **REJECT**.

## TradingView Indicator for AI Agents

Pine dan prompt antarmuka; audit bar close dan repaint sebelum adaptasi.

- Revisi `f1aa6ce185f943f1e825f638c10b1201ef0e1e0a` di `/workspace/upstreams/strategy/tradingview-indicator-for-ai-agents`. [tradingview-indicator-for-ai-agents](https://github.com/roan-maverick/tradingview-indicator-for-ai-agents/tree/f1aa6ce185f943f1e825f638c10b1201ef0e1e0a)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE`. Manifest `tidak ditemukan di root`.
- `ai-agent-lens.pine`. [Berkas sumber](https://github.com/roan-maverick/tradingview-indicator-for-ai-agents/blob/f1aa6ce185f943f1e825f638c10b1201ef0e1e0a/ai-agent-lens.pine)
- `agent/AGENT_PROMPT.md`. [Berkas sumber](https://github.com/roan-maverick/tradingview-indicator-for-ai-agents/blob/f1aa6ce185f943f1e825f638c10b1201ef0e1e0a/agent/AGENT_PROMPT.md)
- Keputusan **REFERENCE ONLY**.

## JaneStreetETC22

Kode kompetisi yang teridentifikasi melalui metadata GitHub dan sumber lokal. Jalur market maker kompetisi tidak sesuai dengan kontrak XAU dan tidak dijalankan.

- Revisi `35143714fb18506b7b4677c6cd47bc28b670307e` di `/workspace/upstreams/strategy/JaneStreetETC22`. [JaneStreetETC22](https://github.com/EnriqueKhai/JaneStreetETC22/tree/35143714fb18506b7b4677c6cd47bc28b670307e)
- Lisensi metadata `BSD-3-Clause`. Berkas lisensi/notice `LICENSE`. Manifest `tidak ditemukan di root`.
- `jane_street.py` memuat `Exchange, __init__`. [Berkas sumber](https://github.com/EnriqueKhai/JaneStreetETC22/blob/35143714fb18506b7b4677c6cd47bc28b670307e/jane_street.py)
- `market_maker.py` memuat `Dir, MarketMaker, __init__, listen`. [Berkas sumber](https://github.com/EnriqueKhai/JaneStreetETC22/blob/35143714fb18506b7b4677c6cd47bc28b670307e/market_maker.py)
- Keputusan **REFERENCE ONLY**.

## Smart Money Concepts

FVG upstream mengisi candle tengah menggunakan shift negatif dan hasil mitigasi memerlukan masa depan. Adaptasi konsep menunggu bar kanan; swing/BOS/liquidity memakai definisi lokal yang lebih sempit.

- Revisi `1b62fd6c41e1f508e7ed76831a039fa4c82d42f6` di `/workspace/upstreams/strategy/smart-money-concepts`. [smart-money-concepts](https://github.com/joshyattridge/smart-money-concepts/tree/1b62fd6c41e1f508e7ed76831a039fa4c82d42f6)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE`. Manifest `setup.py`.
- `smartmoneyconcepts/smc.py` memuat `inputvalidator, dfcheck, wrap, apply, decorate, smc, fvg, swing_highs_lows`. [Berkas sumber](https://github.com/joshyattridge/smart-money-concepts/blob/1b62fd6c41e1f508e7ed76831a039fa4c82d42f6/smartmoneyconcepts/smc.py)
- Keputusan **ADAPT**.

## Textual

Lifecycle App dan event loop TUI. CLI penelitian sudah mencakup reproduksi saat ini.

- Revisi `5e5b7ef58b8c5572c13a3ff9027d756623661495` di `/workspace/upstreams/ui/textual`. [textual](https://github.com/Textualize/textual/tree/5e5b7ef58b8c5572c13a3ff9027d756623661495)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE`. Manifest `Makefile, pyproject.toml`.
- `src/textual/app.py` memuat `SystemCommand, get_system_commands_provider, AppError, ActionError, ScreenError, ScreenStackError, ModeError, InvalidModeError`. [Berkas sumber](https://github.com/Textualize/textual/blob/5e5b7ef58b8c5572c13a3ff9027d756623661495/src/textual/app.py)
- Keputusan **DEFER**.

## Chronos

Pipeline inferensi menurut generasi model. Isolasi Torch/weights, evaluasi incremental value pada holdout.

- Revisi `e92ce1f306e69c4a2f734057178dc33b7d11e218` di `/workspace/upstreams/model/chronos-forecasting`. [chronos-forecasting](https://github.com/amazon-science/chronos-forecasting/tree/e92ce1f306e69c4a2f734057178dc33b7d11e218)
- Lisensi metadata `Apache-2.0`. Berkas lisensi/notice `LICENSE, NOTICE`. Manifest `pyproject.toml`.
- `src/chronos/chronos2/pipeline.py` memuat `Chronos2Pipeline, __init__, _get_prob_mass_per_quantile_level, model_context_length, model_output_patch_size, model_prediction_length, quantiles, max_output_patches`. [Berkas sumber](https://github.com/amazon-science/chronos-forecasting/blob/e92ce1f306e69c4a2f734057178dc33b7d11e218/src/chronos/chronos2/pipeline.py)
- `src/chronos/chronos3/pipeline.py` memuat `Chronos3Pipeline, __init__, compile, model_context_length, model_output_patch_size, model_prediction_length, quantiles, max_output_patches`. [Berkas sumber](https://github.com/amazon-science/chronos-forecasting/blob/e92ce1f306e69c4a2f734057178dc33b7d11e218/src/chronos/chronos3/pipeline.py)
- Keputusan **DEFER**.

## Gemini-TradingAgents

Nama ambigu. Pencarian menemukan 51bodila/Gemini-TradingAgents, wangfeng-lab/tradingagents-gemini dan racerlind/Gemini-TradingAgents. Registry tidak mengidentifikasi proyek yang dimaksud.

- Keputusan **DEFER**.

## Claude Code

Produk/layanan/model eksternal atau identitas repo belum terverifikasi.

- Keputusan **DEFER**.

## OpenMausBot

Aplikasi agen serta runtime browser; permukaan otorisasi dan eksekusi lokal tidak dibutuhkan.

- Revisi `066e4877733013f1178a66056ad5d037db66d1f1` di `/workspace/upstreams/agents/OpenMausBot`. [OpenMausBot](https://github.com/milind-soni/OpenMausBot/tree/066e4877733013f1178a66056ad5d037db66d1f1)
- Lisensi metadata `Apache-2.0`. Berkas lisensi/notice `LICENSE, NOTICE`. Manifest `package.json`.
- `src/App.tsx`. [Berkas sumber](https://github.com/milind-soni/OpenMausBot/blob/066e4877733013f1178a66056ad5d037db66d1f1/src/App.tsx)
- `server/browser-runtime.ts` memuat `browserRuntimeEnv, attachesToChrome, ownsBrowserViewport, TransportError, formatBrowserTiming, isSettledBrowserFailure, BrowserClient, BrowserRuntime`. [Berkas sumber](https://github.com/milind-soni/OpenMausBot/blob/066e4877733013f1178a66056ad5d037db66d1f1/server/browser-runtime.ts)
- Keputusan **REFERENCE ONLY**.

## Hermes

Runtime agen dan memory provider. Gunakan pola pengelolaan catatan saja setelah evaluasi kredensial dan alat.

- Revisi `4519129183ad05333b8877b2702de8837e140565` di `/workspace/upstreams/agents/hermes-agent`. [hermes-agent](https://github.com/NousResearch/hermes-agent/tree/4519129183ad05333b8877b2702de8837e140565)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE`. Manifest `package.json, pyproject.toml, setup.py`.
- `run_agent.py` memuat `_launch_cwd_for_session, _gateway_origin_json, _quietly, _call_engine_hook, _positive_int, _review_should_defer, _review_queue_key, _notify_context_engine_session_end`. [Berkas sumber](https://github.com/NousResearch/hermes-agent/blob/4519129183ad05333b8877b2702de8837e140565/run_agent.py)
- `agent/agent_init_memory_provider.py` memuat `_unavailable_warning_key, _warn_once, _warn_memory_provider_unavailable, resolve_memory_provider, _stored_transcript_kwargs, _memory_provider_init_kwargs`. [Berkas sumber](https://github.com/NousResearch/hermes-agent/blob/4519129183ad05333b8877b2702de8837e140565/agent/agent_init_memory_provider.py)
- Keputusan **REFERENCE ONLY**.

## Graphify

Pembangunan dan analisis graph lokal. Bandingkan terhadap pencarian Markdown untuk kebutuhan retrieval.

- Revisi `da1245e367935c31d41d6ec99d9d9b6f6f213134` di `/workspace/upstreams/agents/graphify`. [graphify](https://github.com/Graphify-Labs/graphify/tree/da1245e367935c31d41d6ec99d9d9b6f6f213134)
- Lisensi metadata `Apache-2.0`. Berkas lisensi/notice `LICENSE, LICENSE-MIT, NOTICE`. Manifest `pyproject.toml`.
- `graphify/build.py` memuat `_is_ast_tier, _backfill_origin, _lost_saved_semantic_nodes, _renamed_present, _dedup_shrink_allowance, _evidence, _evidence_sort_key, edge_evidence`. [Berkas sumber](https://github.com/Graphify-Labs/graphify/blob/da1245e367935c31d41d6ec99d9d9b6f6f213134/graphify/build.py)
- `graphify/analyze.py` memuat `_cross_language, _node_community_map, _is_file_node, _is_json_key_node, god_nodes, surprising_connections, _is_concept_node, _is_contains_only_ast_node`. [Berkas sumber](https://github.com/Graphify-Labs/graphify/blob/da1245e367935c31d41d6ec99d9d9b6f6f213134/graphify/analyze.py)
- Keputusan **DEFER**.

## PumpPortal

Produk/layanan/model eksternal atau identitas repo belum terverifikasi.

- Keputusan **DEFER**.

## Helius

Produk/layanan/model eksternal atau identitas repo belum terverifikasi.

- Keputusan **DEFER**.

## DEX Screener

Produk/layanan/model eksternal atau identitas repo belum terverifikasi.

- Keputusan **DEFER**.

## DuckDB

Basis analitik V5 yang sudah diuji pada versi 1.4.4; tidak menambah database runtime V6 dari versi source yang diklon.

- Revisi `000fa8f4db187dc6edf4694b40fd4a6336ee3270` di `/workspace/upstreams/data/duckdb`. [duckdb](https://github.com/duckdb/duckdb/tree/000fa8f4db187dc6edf4694b40fd4a6336ee3270)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE`. Manifest `Makefile`.
- `src/main/connection.cpp`. [Berkas sumber](https://github.com/duckdb/duckdb/blob/000fa8f4db187dc6edf4694b40fd4a6336ee3270/src/main/connection.cpp)
- `src/storage/storage_manager.cpp` memuat `SingleFileTableIOManager, SingleFileStorageCommitState`. [Berkas sumber](https://github.com/duckdb/duckdb/blob/000fa8f4db187dc6edf4694b40fd4a6336ee3270/src/storage/storage_manager.cpp)
- Keputusan **ADOPT AS DEPENDENCY**.

## Polars

Parser CSV dan lazy scan. Parser Decimal standar mencukupi fixture; butuh profil sebelum menambah native wheel.

- Revisi `bb50785ef016b8eddbf5c637c9ee31761558aab8` di `/workspace/upstreams/data/polars`. [polars](https://github.com/pola-rs/polars/tree/bb50785ef016b8eddbf5c637c9ee31761558aab8)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE`. Manifest `Cargo.toml, Makefile`.
- `crates/polars-io/src/csv/read/parser.rs` memuat `count_rows, count_rows_from_reader_par, count_rows_from_slice_par, is_comment_line, next_line_position_naive, next_line_position, accept_line, is_whitespace`. [Berkas sumber](https://github.com/pola-rs/polars/blob/bb50785ef016b8eddbf5c637c9ee31761558aab8/crates/polars-io/src/csv/read/parser.rs)
- `crates/polars-lazy/src/scan/catalog.rs` memuat `scan_catalog_table`. [Berkas sumber](https://github.com/pola-rs/polars/blob/bb50785ef016b8eddbf5c637c9ee31761558aab8/crates/polars-lazy/src/scan/catalog.rs)
- Keputusan **DEFER**.

## FastAPI

Routing dan app ASGI. Membuka permukaan HTTP yang belum diperlukan CLI.

- Revisi `0124309edd2a59c8413716739e267c4f4e6e2d14` di `/workspace/upstreams/api/fastapi`. [fastapi](https://github.com/fastapi/fastapi/tree/0124309edd2a59c8413716739e267c4f4e6e2d14)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE`. Manifest `pyproject.toml`.
- `fastapi/applications.py` memuat `FastAPI, __init__, read_items, Item, build_middleware_stack, openapi, setup, openapi`. [Berkas sumber](https://github.com/fastapi/fastapi/blob/0124309edd2a59c8413716739e267c4f4e6e2d14/fastapi/applications.py)
- `fastapi/routing.py` memuat `request_response, app, app, websocket_session, app, app, _AsyncLiftContextManager, __init__`. [Berkas sumber](https://github.com/fastapi/fastapi/blob/0124309edd2a59c8413716739e267c4f4e6e2d14/fastapi/routing.py)
- Keputusan **DEFER**.

## Obsidian

Produk/layanan/model eksternal atau identitas repo belum terverifikasi.

- Keputusan **DEFER**.

## SQLite

Pager dan virtual database engine melalui modul stdlib sqlite3; satu transaksi untuk satu replay.

- Revisi `b5cfd9aae8ea50bfb1a31b9171f06379220bb9f2` di `/workspace/upstreams/data/sqlite`. [sqlite](https://github.com/sqlite/sqlite/tree/b5cfd9aae8ea50bfb1a31b9171f06379220bb9f2)
- Lisensi metadata `NOASSERTION`. Berkas lisensi/notice `LICENSE.md`. Manifest `tidak ditemukan di root`.
- `src/vdbe.c`. [Berkas sumber](https://github.com/sqlite/sqlite/blob/b5cfd9aae8ea50bfb1a31b9171f06379220bb9f2/src/vdbe.c)
- `src/pager.c`. [Berkas sumber](https://github.com/sqlite/sqlite/blob/b5cfd9aae8ea50bfb1a31b9171f06379220bb9f2/src/pager.c)
- Keputusan **ADOPT AS DEPENDENCY**.

## HftBacktest

Model partial fill dan binding Python untuk riset antrean; membutuhkan data mikrostruktur.

- Revisi `5f3ec40b2afb764e0fea112f941ed85523ef4e88` di `/workspace/upstreams/engine/hftbacktest`. [hftbacktest](https://github.com/nkaz001/hftbacktest/tree/5f3ec40b2afb764e0fea112f941ed85523ef4e88)
- Lisensi metadata `MIT`. Berkas lisensi/notice `LICENSE`. Manifest `Cargo.toml`.
- `hftbacktest/src/backtest/proc/partialfillexchange.rs` memuat `new, check_if_sell_filled, check_if_buy_filled, fill, remove_filled_orders, on_bid_qty_chg, on_ask_qty_chg, on_best_bid_update`. [Berkas sumber](https://github.com/nkaz001/hftbacktest/blob/5f3ec40b2afb764e0fea112f941ed85523ef4e88/hftbacktest/src/backtest/proc/partialfillexchange.rs)
- `py-hftbacktest/src/backtest.rs` memuat `handle_result`. [Berkas sumber](https://github.com/nkaz001/hftbacktest/blob/5f3ec40b2afb764e0fea112f941ed85523ef4e88/py-hftbacktest/src/backtest.rs)
- Keputusan **STANDALONE SERVICE**.

## Binance Vision

Utilitas HTTP archive dan tata nama V5. Hak dataset terpisah; tidak sesuai untuk XAU/USD.

- Revisi `d571690eb66760763b0bd6e27e8cd35603c7e244` di `/workspace/upstreams/data/binance-public-data`. [binance-public-data](https://github.com/binance/binance-public-data/tree/d571690eb66760763b0bd6e27e8cd35603c7e244)
- Lisensi metadata `belum tercantum`. Berkas lisensi/notice `tidak ditemukan di root`. Manifest `tidak ditemukan di root`.
- `python/download-kline.py` memuat `download_monthly_klines, download_daily_klines`. [Berkas sumber](https://github.com/binance/binance-public-data/blob/d571690eb66760763b0bd6e27e8cd35603c7e244/python/download-kline.py)
- `python/utility.py` memuat `get_destination_dir, get_download_url, get_all_symbols, download_file, convert_to_date_object, get_start_end_date_objects, match_date_regex, check_directory`. [Berkas sumber](https://github.com/binance/binance-public-data/blob/d571690eb66760763b0bd6e27e8cd35603c7e244/python/utility.py)
- Keputusan **REFERENCE ONLY**.

## LEAN

Orkestrasi engine C# dan transaksi backtest, memerlukan .NET serta data/vendor mapping baru. Cadangan.

- Revisi `5871a1d2832b2e604d65060abce3ecd5d9a14c6a` di `/workspace/upstreams/engine/Lean`. [Lean](https://github.com/QuantConnect/Lean/tree/5871a1d2832b2e604d65060abce3ecd5d9a14c6a)
- Lisensi metadata `Apache-2.0`. Berkas lisensi/notice `LICENSE`. Manifest `QuantConnect.Lean.sln`.
- `Engine/Engine.cs` memuat `Engine`. [Berkas sumber](https://github.com/QuantConnect/Lean/blob/5871a1d2832b2e604d65060abce3ecd5d9a14c6a/Engine/Engine.cs)
- `Engine/TransactionHandlers/BacktestingTransactionHandler.cs` memuat `BacktestingTransactionHandler`. [Berkas sumber](https://github.com/QuantConnect/Lean/blob/5871a1d2832b2e604d65060abce3ecd5d9a14c6a/Engine/TransactionHandlers/BacktestingTransactionHandler.cs)
- Keputusan **DEFER**.

## NautilusTrader V2

RC10 menjalankan demo fanout tanpa fsspec. API import v1 putus dan paritas fill/risk XAU belum diperiksa.

- Revisi `09d9233f940a52eeba235063367dc3338cd15313` di `/workspace/upstreams/engine/nautilus-v2`. [nautilus_trader](https://github.com/nautechsystems/nautilus_trader/tree/09d9233f940a52eeba235063367dc3338cd15313)
- Lisensi metadata `LGPL-3.0`. Berkas lisensi/notice `LICENSE`. Manifest `Cargo.toml, Makefile`.
- `examples/backtest/signal_reentrancy.py` memuat `PublishingActor, on_start, on_signal, ObservingActor, on_start, on_signal, InitialPublisher, on_start`. [Berkas sumber](https://github.com/nautechsystems/nautilus_trader/blob/09d9233f940a52eeba235063367dc3338cd15313/examples/backtest/signal_reentrancy.py)
- `python/nautilus_trader/backtest/__init__.py`. [Berkas sumber](https://github.com/nautechsystems/nautilus_trader/blob/09d9233f940a52eeba235063367dc3338cd15313/python/nautilus_trader/backtest/__init__.py)
- Keputusan **DEFER**.

