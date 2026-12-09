"""Run reproducible, offline Mission 21 acceptance demonstrations in a fresh folder."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from time import perf_counter
from unittest.mock import patch

from azworxquant.v6 import orchestrator as research
from azworxquant.v6.ledger import encode
from azworxquant.v6.terminal_jobs import controlled_root


class DemonstrationInterrupted(Exception):
    pass


def demonstrate(directory):
    results = {}
    scenarios = {
        "A-deterministic": {},
        "B-mock-routing": {"mode": "mock", "max_cycles": 1, "request_budget": 7},
        "C-negative-result": {"max_cycles": 1},
        "D-rejected-proposal": {},
        "E-budget": {"mode": "mock", "request_budget": 2},
        "F-recovery": {"max_cycles": 1},
        "G-cancel": {},
        "H-unavailable": {"required_evidence": ["macro"]},
    }

    for name, inputs in scenarios.items():
        root = directory / name
        root.mkdir()
        config = research.configuration(inputs)
        started = perf_counter()
        if name.startswith("D"):
            with patch.object(research, "propose", side_effect=lambda *args: {
                **research.proposal_template(*args), "strategy": "unapproved",
            }):
                trace = research.run(root, config)
        elif name.startswith("F"):
            append = research.append

            def checkpoint(*args, **kwargs):
                if args[4] == "experiment":
                    raise DemonstrationInterrupted
                return append(*args, **kwargs)

            try:
                with patch.object(research, "append", checkpoint):
                    research.run(root, config)
            except DemonstrationInterrupted:
                with patch.object(research.lab, "execute", side_effect=AssertionError("duplicate experiment")):
                    trace = research.run(root, config)
        elif name.startswith("G"):
            cancellation = root / "cancel.request"

            def cancel_after_checkpoint(row):
                if row["stage"] == "features":
                    cancellation.touch()

            trace = research.run(root, config, cancelled=cancellation.exists, after_checkpoint=cancel_after_checkpoint)
        else:
            trace = research.run(root, config)
        elapsed = perf_counter() - started
        trace_bytes = json.dumps(json.loads(encode(trace)), indent=2).encode() + b"\n"
        (root / "trace.json").write_bytes(trace_bytes)
        experiments = [r["output"] for r in trace if r["stage"] == "experiment" and r["status"] == "completed"]
        stats = []
        for artifact in experiments:
            batch = research.read_batch(root, artifact["batch"])
            stats.append({"batch": batch["id"], "trials": len(batch["evidence"]["rows"]),
                          "seconds": batch["telemetry"]["elapsed_seconds"]})
        outcomes = [r["output"]["challenger"] for r in trace if r["stage"] == "evaluation" and r["status"] == "completed"]
        database = root / "experiments.sqlite"
        unique_batches = 0
        if database.exists():
            with closing(sqlite3.connect(database)) as db:
                unique_batches = db.execute("SELECT count(*) FROM strategy_batches").fetchone()[0]
        results[name] = {
            **trace[-1]["output"], "session_id": root.name, "trace_sha256": sha256(trace_bytes).hexdigest(),
            "session_seconds": elapsed, "stages": [{k: r[k] for k in (
                "id", "cycle", "stage", "mode", "status", "input_sha256", "output_sha256", "seconds", "error",
            )} for r in trace],
            "rss_bytes": research.lab.peak_memory(), "sqlite_bytes": sum(p.stat().st_size for p in root.glob("*.sqlite")),
            "attempts": [a for r in trace if r["stage"] == "council" for a in r["output"].get("attempts", [])],
            "experiments": stats, "unique_batches": unique_batches, "challenger_outcomes": outcomes,
            "memory": [r["output"] for r in trace if r["stage"] == "reflection" and r["status"] == "completed"],
        }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    root = controlled_root(parser.parse_args().output)
    root.mkdir(parents=True, mode=0o700)
    results = demonstrate(root)
    (root / "summary.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    for name, data in results.items():
        print(f"{name}: {data['completed_cycles']} cycle(s); {data['stop']}")


if __name__ == "__main__":
    main()
