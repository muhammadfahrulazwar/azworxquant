"""Reproduce a synthetic Strategy Research Lab batch in the bounded job supervisor."""
import argparse
from contextlib import closing
from decimal import Decimal
import json
from pathlib import Path
import sqlite3
from time import sleep

from azworxquant.v6.strategy_critique import verified_review
from azworxquant.v6.strategy_lab import DEFAULT_CONFIG, read_experiment
from azworxquant.v6.terminal_jobs import Jobs, safe_file


def run(workspace, research):
    jobs = Jobs(workspace)
    try:
        spec = {"kind": "strategy-lab", "dataset": "strategy-lab-v1", "strategy": "S3",
                "engine": "stdlib-reference", "research": research}
        job, reused = jobs.submit(spec)
        while job["state"] in ("queued", "running"):
            sleep(0.05)
            job = jobs.get(job["id"])
        if job["state"] != "completed":
            raise ValueError(job["error"] or job["state"])
        directory = jobs.root / job["id"]
        receipt = json.loads(safe_file(directory, "result.json", limit=4096).read_text())
        database = safe_file(directory, "experiments.sqlite")
        memory = safe_file(directory, "memory.sqlite")
        with closing(sqlite3.connect(database)) as db:
            batch = read_experiment(db, receipt["batch_id"])
        review = verified_review(batch, memory)
        rows = batch["evidence"]["rows"]
        validation = [r for r in rows if r["spec"]["partition"] == "validation"]
        scenarios = {}
        for case in batch["evidence"]["manifest"]["scenarios"]:
            scenarios[case] = {
                strategy: str(sum(Decimal(r["outcome"]["metrics"]["net_pnl_usd"])
                                  for r in validation if (r["spec"]["scenario"], r["spec"]["strategy"]) == (case, strategy)))
                for strategy in ("S0", "S1", "S2", "S3")}
        timing = batch["telemetry"]
        return {
            "batch_id": batch["id"], "job_id": job["id"], "reused": reused, "runs": len(rows),
            "development_runs": len(rows) - len(validation), "validation_runs": len(validation),
            "holdout_runs": batch["evidence"]["holdout_runs"], "folds": batch["evidence"]["folds"],
            "session_manifest": batch["evidence"]["manifest"]["dataset"], "validation_net_usd": scenarios,
            "elapsed_seconds": timing["elapsed_seconds"], "job_seconds": job["duration"],
            "feature_seconds": sum(t["feature_seconds"] for t in timing["runs"].values()),
            "runs_per_second": len(rows) / timing["elapsed_seconds"], "peak_rss_bytes": timing["peak_rss_bytes"],
            "registry_bytes": database.stat().st_size, "memory_bytes": memory.stat().st_size,
            "memory_limit_enforced": receipt["memory_limit_enforced"], "council_roles": len(review["opinions"]),
            "review": review["development"], "episode_id": review["failure"]["episode_id"],
            "graph_links": review["graph_links"],
        }
    finally:
        jobs.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--lookbacks", nargs="+", type=int, default=DEFAULT_CONFIG["lookbacks"])
    parser.add_argument("--dip-cents", nargs="+", type=int, default=DEFAULT_CONFIG["dip_cents"])
    args = parser.parse_args()
    try:
        summary = run(args.workspace, {**DEFAULT_CONFIG, "lookbacks": args.lookbacks, "dip_cents": args.dip_cents})
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
