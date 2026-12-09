# AzworxQuant | Foundation v0.1.0

Self-Evolving Trading Intelligence — research first, evidence first, paper only.

**Status:** offline foundation with Phase 02 candidate market data code on feature branch. Not a trading bot; no verified real exchange connection, order execution, strategy, dashboard, or actual funds. All bundled prices are synthetic test data. The product specification is v5.0; software is v0.1.0.

## Run on a local computer

Python 3.12 or 3.13 is the initial CI target. No pip install is required for this package; run from this folder.

```sh
python -m azworxquant doctor
python -m unittest discover -s tests -v
python -m azworxquant replay fixtures/synthetic_btc_idr_1h.jsonl
```

On Windows, use `py -3.13` in place of `python` if necessary. Run only in an isolated project directory. The CLI exits with status 2 and `HALTED` for invalid configuration or replay data. It does not create orders. Do not provide any API key or wallet.

Start with [MASTER_PRD.md](MASTER_PRD.md), [MASTER_PLAN.md](MASTER_PLAN.md), [PROJECT_STATE.md](PROJECT_STATE.md), and [TASKS.md](TASKS.md). [AGENTS.md](AGENTS.md) defines the coding-agent contract. [RESEARCH_DATABASE.md](RESEARCH_DATABASE.md) explains the evidence inventory. Tests and actual local command output are in `tests/` and `evidence/`.

Scope v5 supersedes earlier futures and Solana MVP choices, not the long-term vision. Do not merge into an existing repository until its history and files have been compared. No open-source license for the original project is selected on the owner's behalf; keep private until decided.

Phase 02 candidate fixture runbook: [docs/runbooks/market-data.md](docs/runbooks/market-data.md). G02 remains gated.
