"""Unified executable AI research runtime for V6.1 Mission 09.

Connects verified ledger runs, prediction analysis, council registry,
episodic/semantic memory, knowledge graph, Obsidian vault, and dashboard
without altering frozen evaluators, risk limits, or execution gates.
"""

import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile

from azworxquant.market_data.core import checksum, publish
from azworxquant.v6.council import cycle as council_cycle, verified_experiments
from azworxquant.v6.dashboard import BUNDLE_SHA256, LICENSE_SHA256, render as render_dashboard
from azworxquant.v6.knowledge_graph import benchmark_retrieval, build_knowledge_graph
from azworxquant.v6.learning import (
    OfflineRuleCouncilProvider,
    _validate_external_path,
    export_obsidian_vault,
    propose_next_hypothesis,
    run_structured_council,
    verified_council_runs,
    verified_lessons,
)
from azworxquant.v6.ledger import encode


def local_ai_readiness() -> dict:
    """Report verified local AI runtime availability and resource-aware bounds."""
    return {
        "active_provider": OfflineRuleCouncilProvider.provider_id,
        "local_llm_status": "BLOCKED",
        "reason": (
            "7.33 GB RAM CPU-only host without discrete GPU, Ollama, or hash-pinned "
            "quantized local LLM weights; llama-cpp-python 0.3.38 lacks cp313 wheels."
        ),
        "bounds": {
            "max_context_chars": 2048,
            "max_output_tokens": 256,
            "max_rss_mb": 4096,
            "timeout_seconds": 30.0,
        },
        "engine_gate": "CLOSED_UNTIL_2026_12_10_10_08_15_WIB",
    }


def run_research_pipeline(
    *,
    ledger_path: Path,
    registry_path: Path,
    memory_path: Path,
    vault_dir: Path,
    champion_id: str,
    challenger_ids: list[str],
    journal_path: Path | None = None,
    dashboard_out: Path | None = None,
    bundle_bytes: bytes | None = None,
    license_bytes: bytes | None = None,
    provider=None,
) -> dict:
    """Execute end-to-end research cycles from verified ledger to dashboard."""
    _validate_external_path(memory_path, ledger_path, registry_path)
    _validate_external_path(vault_dir, ledger_path, registry_path)

    cycle_results = []
    for chall_id in challenger_ids:
        exp_id, record = council_cycle(
            ledger_path, registry_path, champion_id, chall_id, journal=journal_path
        )
        council_out = run_structured_council(memory_path, exp_id, record, provider=provider)
        proposal = propose_next_hypothesis(
            memory_path,
            record["propose"]["strategy_candidate"],
            record["record"]["dataset"],
        )
        cycle_results.append({
            "experiment_id": exp_id,
            "council_run_id": council_out["council_run_id"],
            "prior_episodes_retrieved": len(council_out["prior_episode_ids"]),
            "evaluator_status": record["propose"]["status"],
            "proposal": proposal,
        })

    with closing(sqlite3.connect(registry_path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        verified_reg = list(verified_experiments(db))

    graph = build_knowledge_graph(memory_path)
    vault_info = export_obsidian_vault(memory_path, vault_dir)
    lessons = verified_lessons(memory_path)
    council_runs = verified_council_runs(memory_path)
    bench = benchmark_retrieval(memory_path, iterations=25)

    dashboard_written = None
    if dashboard_out is not None and bundle_bytes is not None and license_bytes is not None:
        html_bytes = render_dashboard(
            ledger_path,
            champion_id,
            bundle_bytes,
            license_bytes,
            compare=challenger_ids,
            journal=journal_path,
            registry=registry_path,
            memory=memory_path,
        )
        publish(dashboard_out, html_bytes)
        dashboard_written = str(dashboard_out)

    return {
        "ai_readiness": local_ai_readiness(),
        "cycles": cycle_results,
        "verified_registry_count": len(verified_reg),
        "verified_lessons_count": len(lessons),
        "verified_council_runs_count": len(council_runs),
        "knowledge_graph_nodes": len(graph.nodes),
        "knowledge_graph_edges": sum(len(v) for v in graph.edges.values()),
        "vault": vault_info,
        "retrieval_benchmark": bench,
        "dashboard": dashboard_written,
    }


def _seed_demo_ledger(ledger_path: Path, dataset_sha: str) -> tuple[str, list[str]]:
    """Create a synthetic verified ledger with S0 champion and S1/S2 challengers."""
    def _insert_run(db, strategy: str, net_pnl: str, dd: str) -> str:
        manifest = {
            "strategy": strategy,
            "scenario": "baseline",
            "partition": "holdout",
            "dataset": {"sha256": dataset_sha},
            "split": "synthetic-split-v1",
            "engine": "synthetic-fixture",
            "code_sha256": "0" * 64,
            "configuration": {"synthetic": True},
        }
        evidence = {
            "replay": {
                "strategy": strategy,
                "synthetic": True,
                "cash_usd": "1000.00",
                "net_pnl_usd": net_pnl,
                "max_drawdown_usd": dd,
                "fills": [],
                "orders": [],
            },
            "bars": [
                {"start": "2026-12-07T00:00:00+00:00", "open": "2650", "high": "2651", "low": "2649", "close": "2650.5"}
            ],
            "structure": [{"available_at": "2026-12-07T00:00:00+00:00", "minutes": 1, "kind": "ob"}],
            "equity": [{"utc": "2026-12-07T00:00:00+00:00", "equity": 1000.0, "drawdown": 0.0}],
            "metrics": {"net_pnl_usd": net_pnl, "drawdown_usd": dd, "closed_trades": 0, "rejections": 0},
        }
        man_json = encode(manifest)
        ev_json = encode(evidence)
        run_id = checksum(man_json.encode())
        digest = checksum(encode([man_json, ev_json]).encode())
        db.execute("INSERT INTO simulation_run VALUES (?, ?, ?, ?)", (run_id, man_json, ev_json, "completed"))
        db.execute("INSERT INTO simulation_integrity VALUES (?, ?)", (run_id, digest))
        return run_id

    with closing(sqlite3.connect(ledger_path)) as db, db:
        db.execute("CREATE TABLE simulation_run (id TEXT PRIMARY KEY, manifest TEXT NOT NULL, evidence TEXT NOT NULL, status TEXT NOT NULL)")
        db.execute("CREATE TABLE simulation_integrity (run_id TEXT PRIMARY KEY, digest TEXT NOT NULL)")
        s0 = _insert_run(db, "S0", "0.00", "0.00")
        s1 = _insert_run(db, "S1", "1.10", "0.40")
        s2 = _insert_run(db, "S2", "1.25", "0.50")
    return s0, [s1, s2]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="Run self-contained synthetic 2-cycle demo")
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--registry", type=Path)
    parser.add_argument("--memory", type=Path)
    parser.add_argument("--vault", type=Path)
    parser.add_argument("--champion")
    parser.add_argument("--challenger", action="append", default=[])
    parser.add_argument("--journal", type=Path)
    args = parser.parse_args()

    if args.demo:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = root / "ledger.sqlite"
            champ, challs = _seed_demo_ledger(ledger, "d" * 64)
            summary = run_research_pipeline(
                ledger_path=ledger,
                registry_path=root / "registry.sqlite",
                memory_path=root / "memory.sqlite",
                vault_dir=root / "vault",
                champion_id=champ,
                challenger_ids=challs,
            )
            print(json.dumps(summary, indent=2))
        return

    if not all((args.ledger, args.registry, args.memory, args.vault, args.champion, args.challenger)):
        parser.error("Provide --demo or all of --ledger, --registry, --memory, --vault, --champion, --challenger")

    summary = run_research_pipeline(
        ledger_path=args.ledger,
        registry_path=args.registry,
        memory_path=args.memory,
        vault_dir=args.vault,
        champion_id=args.champion,
        challenger_ids=args.challenger,
        journal_path=args.journal,
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
