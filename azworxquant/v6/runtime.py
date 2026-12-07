"""Unified executable AI research runtime for V6.1 Mission 09 & 09B.

Connects real synthetic fixture parsing, candle aggregation, causal market
structure, deterministic paper simulation, council registry, episodic/semantic
memory, knowledge graph, Obsidian vault, and dashboard without altering frozen
evaluators, risk limits, or execution gates.
"""

import argparse
from contextlib import closing
from decimal import Decimal
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import tempfile

from azworxquant.market_data.core import checksum, publish
from azworxquant.v6.candles import CandleAggregator
from azworxquant.v6.council import cycle as council_cycle, verified_experiments
from azworxquant.v6.dashboard import render as render_dashboard
from azworxquant.v6.knowledge_graph import benchmark_retrieval, build_knowledge_graph
from azworxquant.v6.learning import (
    OfflineRuleCouncilProvider,
    _validate_external_path,
    export_learning_summary,
    export_obsidian_vault,
    propose_next_hypothesis,
    run_structured_council,
    verified_council_runs,
    verified_lessons,
)
from azworxquant.v6.ledger import encode
from azworxquant.v6.quotes import parse_fixture
from azworxquant.v6.scalping import EmaCross, FEE, RiskPolicy, START_CASH
from azworxquant.v6.structure import MarketStructure

DEFAULT_FIXTURE = Path(__file__).resolve().parents[2] / "fixtures/synthetic_xauusd_mission01.csv"

CANDIDATE_LLM_ARTIFACT = {
    "model": "Qwen/Qwen2.5-0.5B-Instruct-GGUF",
    "revision": "9217f5db79a29953eb74d5343926648285ec7e67",
    "filename": "qwen2.5-0.5b-instruct-q4_k_m.gguf",
    "size_bytes": 491400032,
    "sha256": "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db",
    "license": "Apache-2.0",
    "expected_rss_mb": 1100,
    "approval_required": True,
}


def local_ai_readiness() -> dict:
    """Inspect actual runtime state, hardware, and engine/LLM availability."""
    ram_gb = None
    try:
        import psutil

        ram_gb = round(psutil.virtual_memory().total / (1024**3), 2)
    except ImportError:
        pass

    has_genai = importlib.util.find_spec("onnxruntime_genai") is not None
    has_nautilus = importlib.util.find_spec("nautilus_trader") is not None
    nautilus_ver = None
    if has_nautilus:
        from importlib.metadata import version

        nautilus_ver = version("nautilus_trader")

    return {
        "active_provider": OfflineRuleCouncilProvider.provider_id,
        "local_llm_status": "BLOCKED",
        "reason": (
            "Owner approval required to download reviewed GGUF artifact "
            f"({CANDIDATE_LLM_ARTIFACT['filename']}, {CANDIDATE_LLM_ARTIFACT['size_bytes']} bytes); "
            "onnxruntime-genai installed=" + str(has_genai)
        ),
        "candidate_artifact": CANDIDATE_LLM_ARTIFACT,
        "hardware": {
            "cpu_cores": os.cpu_count(),
            "ram_gb": ram_gb,
            "onnxruntime_genai_installed": has_genai,
        },
        "bounds": {
            "max_context_chars": 2048,
            "max_output_tokens": 256,
            "max_rss_mb": 4096,
            "timeout_seconds": 30.0,
        },
        "engine_readiness": {
            "nautilus_installed": has_nautilus,
            "nautilus_version": nautilus_ver,
            "native_rc10_gate": "CLOSED_UNTIL_2026_12_10_10_08_15_WIB",
        },
    }


def _simulate_fixture_strategy(
    ticks: list,
    structures: list,
    strategy: str,
) -> dict:
    """Run deterministic pure-stdlib paper simulation over parsed synthetic ticks."""
    cash = Decimal(START_CASH)
    peak = cash
    max_dd = Decimal("0.00")
    agg = CandleAggregator()
    ema = EmaCross()
    policy = RiskPolicy()
    fills: list[dict] = []
    orders: list[dict] = []
    equity: list[dict] = []
    position_price: Decimal | None = None
    closed_trades = 0
    rejections = 0
    entries = 0

    ob_times = {e.available_at for e in structures if e.kind == "order_block"}

    for q in ticks:
        closed = agg.add(q)
        if not closed:
            continue
        sig = ema.signal(closed) if strategy != "S0" else None
        bar = closed[-1]
        if strategy == "S2" and sig == "entry" and bar.available_at not in ob_times and len(ob_times) > 0:
            sig = None

        if sig == "entry" and position_price is None:
            denial = policy.entry_denial(q, cash, entries, False)
            if denial:
                orders.append({"signal_utc": bar.available_at.isoformat(), "status": "denied", "denial": denial})
                rejections += 1
            else:
                position_price = q.ask + policy.slippage
                cash -= policy.fee
                entries += 1
                fills.append({"utc": bar.available_at.isoformat(), "side": "BUY", "price": str(position_price), "fee": str(policy.fee)})
        elif sig == "exit" and position_price is not None:
            exit_price = q.bid - policy.slippage
            pnl = (exit_price - position_price) - policy.fee
            cash += pnl
            closed_trades += 1
            position_price = None
            fills.append({"utc": bar.available_at.isoformat(), "side": "SELL", "price": str(exit_price), "fee": str(policy.fee)})

        mark_equity = cash + ((q.bid - position_price) if position_price is not None else Decimal("0"))
        policy.observe(mark_equity)
        if mark_equity > peak:
            peak = mark_equity
        dd = peak - mark_equity
        if dd > max_dd:
            max_dd = dd
        if bar.minutes == 1:
            equity.append({"utc": bar.available_at.isoformat(), "equity": float(mark_equity), "drawdown": float(dd)})

    net_pnl = cash - Decimal(START_CASH)
    return {
        "replay": {
            "strategy": strategy,
            "synthetic": True,
            "cash_usd": str(cash.quantize(Decimal("0.01"))),
            "net_pnl_usd": str(net_pnl.quantize(Decimal("0.01"))),
            "max_drawdown_usd": str(max_dd.quantize(Decimal("0.01"))),
            "fills": fills,
            "orders": orders,
        },
        "metrics": {
            "net_pnl_usd": str(net_pnl.quantize(Decimal("0.01"))),
            "drawdown_usd": str(max_dd.quantize(Decimal("0.01"))),
            "closed_trades": closed_trades,
            "rejections": rejections,
        },
        "equity": equity,
    }


def build_fixture_ledger(
    ledger_path: Path,
    fixture_path: Path = DEFAULT_FIXTURE,
) -> dict:
    """Build a verified research ledger from authorized synthetic XAU/USD fixtures."""
    raw = fixture_path.read_bytes()
    dataset_sha = checksum(raw)
    ticks = parse_fixture(raw)
    agg = CandleAggregator()
    bars = [b for q in ticks for b in agg.add(q) if b.minutes == 1]
    ms = MarketStructure(1, order_blocks=True)
    structures = [e for b in bars for e in ms.add(b)]

    serialized_bars = [
        {
            "start": b.start.isoformat(),
            "open": str(b.open),
            "high": str(b.high),
            "low": str(b.low),
            "close": str(b.close),
        }
        for b in bars
    ]

    v6_dir = Path(__file__).resolve().parent
    code_sha = checksum(
        b"".join(
            (v6_dir / name).read_bytes()
            for name in ("scalping.py", "candles.py", "structure.py", "runtime.py")
        )
    )

    q1, q2, q3 = len(ticks) // 4, len(ticks) // 2, (3 * len(ticks)) // 4
    windows = {
        "window-a": (ticks[:q1] or ticks, ticks[q1:q2] or ticks),
        "window-b": (ticks[q2:q3] or ticks, ticks[q3:] or ticks),
    }

    def _insert(db, strategy: str, partition: str, split_name: str, slice_ticks: list) -> str:
        sim = _simulate_fixture_strategy(slice_ticks, structures, strategy)
        end_utc = slice_ticks[-1].event_utc
        slice_bars = [
            b for b in serialized_bars if b["start"] <= end_utc.isoformat()
        ]
        slice_structures = [
            {
                "kind": e.kind,
                "direction": e.direction,
                "minutes": e.minutes,
                "available_at": e.available_at.isoformat(),
            }
            for e in structures
            if e.available_at <= end_utc
        ]
        manifest = {
            "strategy": strategy,
            "scenario": "baseline",
            "partition": partition,
            "dataset": {"sha256": dataset_sha},
            "split": split_name,
            "engine": "stdlib-scalping-reference",
            "code_sha256": code_sha,
            "configuration": {"synthetic": True, "fixture": fixture_path.name},
        }
        evidence = {
            **sim,
            "bars": slice_bars,
            "structure": slice_structures,
        }
        man_json = encode(manifest)
        ev_json = encode(evidence)
        run_id = checksum(man_json.encode())
        digest = checksum(encode([man_json, ev_json]).encode())
        db.execute("INSERT OR IGNORE INTO simulation_run VALUES (?, ?, ?, ?)", (run_id, man_json, ev_json, "completed"))
        db.execute("INSERT OR IGNORE INTO simulation_integrity VALUES (?, ?)", (run_id, digest))
        return run_id

    runs: dict[str, str] = {}
    with closing(sqlite3.connect(ledger_path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS simulation_run (id TEXT PRIMARY KEY, manifest TEXT NOT NULL, evidence TEXT NOT NULL, status TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS simulation_integrity (run_id TEXT PRIMARY KEY, digest TEXT NOT NULL)")
        for win_name, (dev_ticks, hold_ticks) in windows.items():
            runs[f"S0:{win_name}:holdout"] = _insert(db, "S0", "holdout", win_name, hold_ticks)
            runs[f"S2:{win_name}:holdout"] = _insert(db, "S2", "holdout", win_name, hold_ticks)
            runs[f"S2:{win_name}:dev"] = _insert(db, "S2", "development", win_name, dev_ticks)

    return {
        "dataset_sha256": dataset_sha,
        "code_sha256": code_sha,
        "ticks": len(ticks),
        "bars": len(bars),
        "structures": len(structures),
        "limitation": "synthetic_128_tick_fixture_insufficient_for_20_date_30_trade_gate",
        "runs": runs,
    }


def run_research_pipeline(
    *,
    ledger_path: Path,
    registry_path: Path,
    memory_path: Path,
    vault_dir: Path,
    cycles: list[dict],
    journal_path: Path | None = None,
    dashboard_out: Path | None = None,
    summary_out: Path | None = None,
    bundle_bytes: bytes | None = None,
    license_bytes: bytes | None = None,
    provider=None,
) -> dict:
    """Execute end-to-end research cycles using dev-only observations for proposals."""
    _validate_external_path(memory_path, ledger_path, registry_path)
    _validate_external_path(vault_dir, ledger_path, registry_path)

    cycle_results = []
    for spec in cycles:
        obs_id = spec.get("observation_id")
        if obs_id is None:
            raise ValueError("development-only observation_id is required for hypothesis generation")
        exp_id, record = council_cycle(
            ledger_path,
            registry_path,
            spec["champion_id"],
            spec["challenger_id"],
            journal=journal_path,
            observation_id=obs_id,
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
            "strategy": record["propose"]["strategy_candidate"],
            "prior_episodes_retrieved": len(council_out["prior_episode_ids"]),
            "prior_episode_ids": council_out["prior_episode_ids"],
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

    summary_written = None
    if summary_out is not None:
        _validate_external_path(summary_out)
        publish(summary_out, export_learning_summary(memory_path).encode("utf-8"))
        summary_written = str(summary_out)

    dashboard_written = None
    if dashboard_out is not None and bundle_bytes is not None and license_bytes is not None:
        _validate_external_path(dashboard_out)
        compare_ids = [c["challenger_id"] for c in cycles]
        html_bytes = render_dashboard(
            ledger_path,
            cycles[0]["champion_id"],
            bundle_bytes,
            license_bytes,
            compare=compare_ids,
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
        "summary": summary_written,
        "retrieval_benchmark": bench,
        "dashboard": dashboard_written,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="Run 2-cycle synthetic fixture research demo")
    parser.add_argument("--output-dir", type=Path, help="Persistent external directory for artifacts")
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE)
    parser.add_argument("--bundle", type=Path, help="Path to verified Lightweight Charts 5.3.0 bundle JS")
    parser.add_argument("--license", type=Path, help="Path to Lightweight Charts 5.3.0 LICENSE")
    args = parser.parse_args()

    if not args.demo and args.output_dir is None:
        parser.error("Provide --demo or --output-dir <external-dir>")

    if args.output_dir is not None:
        root = args.output_dir.resolve()
        _validate_external_path(root)
        root.mkdir(parents=True, exist_ok=True)
        ledger = root / "ledger.sqlite"
        seeded = build_fixture_ledger(ledger, args.fixture)
        runs = seeded["runs"]
        cycles = [
            {"champion_id": runs["S0:window-a:holdout"], "challenger_id": runs["S2:window-a:holdout"], "observation_id": runs["S2:window-a:dev"]},
            {"champion_id": runs["S0:window-b:holdout"], "challenger_id": runs["S2:window-b:holdout"], "observation_id": runs["S2:window-b:dev"]},
        ]
        summary = run_research_pipeline(
            ledger_path=ledger,
            registry_path=root / "registry.sqlite",
            memory_path=root / "memory.sqlite",
            vault_dir=root / "vault",
            cycles=cycles,
            summary_out=root / "research_summary.md",
            dashboard_out=root / "dashboard.html" if (args.bundle and args.license) else None,
            bundle_bytes=args.bundle.read_bytes() if args.bundle else None,
            license_bytes=args.license.read_bytes() if args.license else None,
        )
        print(json.dumps({"fixture": {"ticks": seeded["ticks"], "bars": seeded["bars"], "structures": seeded["structures"]}, **summary}, indent=2))
        return

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        ledger = root / "ledger.sqlite"
        seeded = build_fixture_ledger(ledger, args.fixture)
        runs = seeded["runs"]
        cycles = [
            {"champion_id": runs["S0:window-a:holdout"], "challenger_id": runs["S2:window-a:holdout"], "observation_id": runs["S2:window-a:dev"]},
            {"champion_id": runs["S0:window-b:holdout"], "challenger_id": runs["S2:window-b:holdout"], "observation_id": runs["S2:window-b:dev"]},
        ]
        summary = run_research_pipeline(
            ledger_path=ledger,
            registry_path=root / "registry.sqlite",
            memory_path=root / "memory.sqlite",
            vault_dir=root / "vault",
            cycles=cycles,
            summary_out=root / "research_summary.md",
        )
        print(json.dumps({"fixture": {"ticks": seeded["ticks"], "bars": seeded["bars"], "structures": seeded["structures"]}, **summary}, indent=2))


if __name__ == "__main__":
    main()
