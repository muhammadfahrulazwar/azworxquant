"""A fixed offline task invoked only by the terminal supervisor."""

from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import sys

from azworxquant.v6.forecast_lab import run_benchmark
from azworxquant.v6.macro import MacroLedger
from azworxquant.v6.runtime import _atomic_write_derived, build_fixture_ledger, run_research_pipeline
from azworxquant.v6.terminal_jobs import controlled_root, safe_file, validate_spec


def deny_network(event, _args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise RuntimeError("offline terminal worker")


def execute(root):
    spec = validate_spec(json.loads(safe_file(root, "config.json", limit=2048).read_bytes()))

    def stage(value):
        _atomic_write_derived(root / "stage", value.encode())

    result = {}
    if spec["kind"] == "forecast":
        stage("forecasting")
        with closing(sqlite3.connect(root / "forecast.sqlite")) as db:
            result["forecast_id"] = run_benchmark(db)["id"]
    elif spec["kind"] == "strategy-lab":
        from azworxquant.v6.strategy_critique import critique
        from azworxquant.v6.strategy_lab import configuration, execute as execute_lab, limits

        config = configuration(spec["research"])
        result["memory_limit_enforced"] = limits(config)
        stage("strategy-research")
        database = root / "experiments.sqlite"
        result["batch_id"] = execute_lab(database, config)
        stage("offline-council")
        critique(database, root / "memory.sqlite", result["batch_id"])
    else:
        ledger = root / "simulation.sqlite"
        runs = build_fixture_ledger(ledger, engine_mode=spec["engine"], terminal_development=True)["runs"]
        stage("fixture-verified")
        result["simulations"] = [runs[f"{spec['strategy']}:window-{window}:dev"] for window in ("a", "b")]
        if spec["kind"] == "council":
            stage("offline-council")
            report = run_research_pipeline(
                ledger_path=ledger, registry_path=root / "experiments.sqlite",
                memory_path=root / "memory.sqlite", vault_dir=root / "vault",
                macro_ledger=MacroLedger(safe_file(root.parent, "macro-fixture.sqlite")),
                async_council=True, max_workers=1, cycles=[{"champion_id": runs["S0:window-a:holdout"], "challenger_id": runs["S1:window-a:holdout"],
                         "observation_id": runs["S1:window-a:dev"]}],
            )
            result["council_run_id"] = report["cycles"][0]["council_run_id"]
            result["provider_usage"] = {"attempts": report["provider_usage"]["requests_used"],
                                        "mode": report["cycles"][0]["execution_mode"]}
    stage("verifying-results")
    _atomic_write_derived(root / "result.json", json.dumps(result, allow_nan=False).encode())


if __name__ == "__main__":
    if os.name == "posix":
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (3 * 1024**3, 3 * 1024**3))
        resource.setrlimit(resource.RLIMIT_CPU, (60, 61))
    sys.addaudithook(deny_network)
    execute(controlled_root(Path(sys.argv[1])))
