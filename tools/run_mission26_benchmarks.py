"""Run the existing synthetic strategies and matched forecasts, recording verified artifacts."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

from azworxquant.v6 import strategy_lab as lab
from azworxquant.v6.forecast_lab import run_matched_horizons
from azworxquant.v6.ledger import encode
from azworxquant.v6.orchestrator import prepare_market
from azworxquant.v6.quantitative_benchmark import aligned_forecast_comparison, strategy_comparison
from azworxquant.v6.strategy_critique import critique, verified_review
from azworxquant.v6.terminal_jobs import controlled_root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--chronos", type=Path)
    args = parser.parse_args()
    root = controlled_root(args.workspace)
    root.mkdir(mode=0o700, parents=True)
    database, memory = root / "experiments.sqlite", root / "memory.sqlite"
    batch_id, _ = lab.cached_experiment(database, lab.configuration(lab.DEFAULT_CONFIG))
    critique(database, memory, batch_id)
    with closing(sqlite3.connect(database)) as db:
        batch = lab.read_experiment(db, batch_id)
    market = prepare_market(lab.fixture()[1][0])
    horizon_db = root / "matched-horizons.sqlite"
    with closing(sqlite3.connect(horizon_db)) as db:
        horizons = run_matched_horizons(db)
    result = {"strategy": strategy_comparison(batch), "review": verified_review(batch, memory),
              "forecasts": aligned_forecast_comparison(market, args.chronos.absolute() if args.chronos else None),
              "statistical_horizons": horizons,
              "trial_count": len(batch["evidence"]["rows"]), "telemetry": batch["telemetry"],
              "storage_bytes": sum(path.stat().st_size for path in (database, memory, horizon_db))}
    (root / "benchmark.json").write_text(encode(result) + "\n", encoding="utf-8")
    print(batch_id)


if __name__ == "__main__":
    main()
