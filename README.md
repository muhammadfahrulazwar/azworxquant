# AzworxQuant — V6.1 Research Preview

Self-Evolving Trading Intelligence — research first, evidence first, paper only.

**Status:** integrated local quantitative research platform, validated on synthetic data. This is a research preview, not a trading bot, production deployment, or demonstrated profitable strategy. The software package version remains `0.1.0`; V6.1 identifies the research architecture and mission series.

## What is available

- Local browser-based Research Terminal, deterministic offline research and synthetic backtesting (XAU/USD and BTC/USDT research fixtures).
- Strategy Research Lab, Forecasting Lab, Market Data Terminal, macroeconomic calendar and point-in-time CPI provenance.
- Seven-role research Council and Orchestrator, bounded synthetic experiments, deterministic proposal validation, verified memory and persistent research history.
- Optional isolated NautilusTrader engine and Chronos-Bolt forecasting research; optional engines and artifacts are not required for the offline core.
- Provider-neutral, opt-in AI Gateway supporting gateway-managed routing; offline by default. The seven-role controlled-mock cycle is verified, but full real-provider acceptance through 9Router remains pending.

## Start locally

Use CPython 3.12 or 3.13 x64. Run inside the repository root; keep research workspaces, keys and private artifacts outside the checkout.

### Windows PowerShell

```powershell
py -3.13 -m venv .venv
$env:AQ_TERMINAL_PYTHON = (Resolve-Path ".venv\Scripts\python.exe").Path
& $env:AQ_TERMINAL_PYTHON -m pip install --only-binary=:all: --no-deps --require-hashes -r requirements-v6-terminal.txt
& $env:AQ_TERMINAL_PYTHON -m pip check
.\tools\launch_terminal.ps1
```

### Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: --no-deps --require-hashes -r requirements-v6-terminal.txt
.venv/bin/python -m pip check
AQ_TERMINAL_PYTHON="$PWD/.venv/bin/python" ./tools/launch_terminal.sh --workspace "$HOME/aq/terminal"
```

Open the local URL printed by the launcher on the same computer. The default port is 8788; the service is loopback-only. Do not share the bootstrap URL or any credentials. Charts require the optional hash-verified Lightweight Charts bundle and notice; otherwise tables remain available. Additional pinned analytics, intelligence and browser dependencies and the full test setup are described in the [Terminal runbook](docs/v6/MISSION_18_RUNBOOK.md) and [current verification runbook](docs/v6/MISSION_27_RUNBOOK.md).

### Offline core checks

No optional pip dependencies are required for the legacy core commands:

```sh
python -m azworxquant doctor
python -m azworxquant replay fixtures/synthetic_btc_idr_1h.jsonl
python -m unittest discover -s tests -v
```

Optional-dependency tests may skip in the minimal environment; use the verification runbook for mandatory browser, analytics, intelligence and candidate coverage.

## Verification and boundaries

- The V6 integration PR [#2](https://github.com/muhammadfahrulazwar/azworxquant/pull/2) passed all 36 hosted push and PR checks; the subsequent integration-branch [CI run](https://github.com/muhammadfahrulazwar/azworxquant/actions/runs/48239059657) passed 17/17 jobs.
- Hosted matrices cover Linux/Chromium and Windows/Edge with Python 3.12/3.13, plus synthetic parity and dependency verification. See [Actions](https://github.com/muhammadfahrulazwar/azworxquant/actions) for current commit results.
- Historical admission remains closed. Historical market data is not bundled; official CPI capture does not establish eligible historical vintages. Synthetic results do not demonstrate profitability or live-market performance.
- No live orders, funds, leverage, trading credentials or production deployment. External AI inference requires explicit operator authorization, bounded usage and approved pricing. Mission 27B acceptance remains pending.

## Project documentation

- [Current project state](PROJECT_STATE.md) and [changelog](CHANGELOG.md)
- [V6 architecture](docs/v6/ARCHITECTURE_V6.1.md), [V6 PRD](docs/v6/AZWORXQUANT_MASTER_PRD_V6.0.md) and [V6 engineering plan](docs/v6/AZWORXQUANT_MASTER_PLAN_V6.0.md)
- [V6 runbooks](docs/v6/README.md), [Mission 27 verification](docs/v6/MISSION_27_RUNBOOK.md) and [AI Gateway operator setup](docs/v6/MISSION_22B_RUNBOOK.md)
- [Legacy V5 PRD](MASTER_PRD.md), [legacy plan](MASTER_PLAN.md), [research register](RESEARCH_DATABASE.md) and [agent instructions](AGENTS.md)

Development proceeds through `develop` and focused feature branches. `main` is reserved for reviewed, CI-verified research-preview baselines. Earlier missions and branches are retained as evidence.

The repository is public by owner decision. No new open-source license has been selected for the original AzworxQuant project. Third-party licenses and notices remain applicable to their respective components; this status does not authorize redistribution of private data, model weights or operational artifacts.
