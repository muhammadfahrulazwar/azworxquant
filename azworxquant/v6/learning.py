"""Deterministic episodic memory and continuous learning integration for V6.1 Mission 08.

Builds on the frozen council evaluator and external registry without modifying
strategy execution, risk limits, or promotion gates.
"""

from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3

from azworxquant.market_data.core import checksum
from azworxquant.v6.ledger import encode
from azworxquant.v6.tick_import import REPO

LEARNING_SCHEMA_VERSION = "v6.1-mission08-v1"


def _validate_external_path(path: Path, *forbidden: Path | None) -> Path:
    resolved = path.resolve()
    if resolved.is_relative_to(REPO):
        raise ValueError("learning memory store must be separate and outside the repository")
    for other in forbidden:
        if other is not None and resolved == other.resolve():
            raise ValueError("learning memory store must not collide with ledger or registry")
    return resolved


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def init_memory_db(memory_path: Path) -> Path:
    """Initialize the external SQLite episodic & semantic memory database."""
    resolved = _validate_external_path(memory_path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(resolved)) as db, db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS episodes (
                episode_id TEXT PRIMARY KEY,
                experiment_id TEXT NOT NULL UNIQUE,
                dataset_sha256 TEXT NOT NULL,
                strategy TEXT NOT NULL,
                status TEXT NOT NULL,
                regime_tag TEXT NOT NULL,
                lesson TEXT NOT NULL,
                contradiction TEXT,
                prediction_mae REAL,
                baseline_mae REAL,
                net_pnl_usd TEXT NOT NULL,
                drawdown_usd TEXT NOT NULL,
                rollback_reference TEXT NOT NULL,
                created_utc TEXT NOT NULL,
                payload TEXT NOT NULL
            )"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS lessons (
                lesson_key TEXT PRIMARY KEY,
                strategy TEXT NOT NULL,
                regime_tag TEXT NOT NULL,
                lesson TEXT NOT NULL,
                occurrence_count INTEGER NOT NULL,
                first_seen_utc TEXT NOT NULL,
                last_seen_utc TEXT NOT NULL,
                latest_episode_id TEXT NOT NULL
            )"""
        )
    return resolved


def _classify_regime(record: dict) -> tuple[str, str | None]:
    status = record["propose"]["status"]
    pred = record["observe"].get("prediction", {})
    model_mae = pred.get("model_mae")
    baseline_mae = pred.get("baseline_mae")
    contradiction = record["reflect"].get("contradiction")

    if (
        model_mae is not None
        and baseline_mae is not None
        and model_mae < baseline_mae
        and status != "review-only"
    ):
        return "forecast-vs-pnl-divergence", (
            contradiction or "Lower forecast error does not authorize strategy promotion."
        )
    if status == "unvalidated":
        return "synthetic-or-insufficient-evidence", contradiction
    if status == "rejected":
        return "drawdown-or-pnl-rejection", contradiction
    return "review-ready-candidate", contradiction


def ingest_experiment(
    memory_path: Path,
    experiment_id: str,
    record: dict,
    *,
    created_utc: str | None = None,
) -> dict:
    """Idempotently ingest a council experiment record into episodic and semantic memory."""
    resolved = init_memory_db(memory_path)
    timestamp = created_utc or _utc_now_iso()
    strategy = record["propose"]["strategy_candidate"]
    status = record["propose"]["status"]
    dataset_sha256 = record["record"]["dataset"]
    challenger_metrics = record["evaluate"]["challenger"]
    pred = record["observe"].get("prediction", {})
    regime_tag, contradiction = _classify_regime(record)
    lesson = record["reflect"]["lesson"]
    rollback_ref = record["validate"]["rollback_reference"]

    canonical = {
        "schema": LEARNING_SCHEMA_VERSION,
        "experiment_id": experiment_id,
        "dataset_sha256": dataset_sha256,
        "strategy": strategy,
        "status": status,
        "regime_tag": regime_tag,
        "lesson": lesson,
        "contradiction": contradiction,
        "prediction_mae": pred.get("model_mae"),
        "baseline_mae": pred.get("baseline_mae"),
        "net_pnl_usd": str(challenger_metrics["net_pnl_usd"]),
        "drawdown_usd": str(challenger_metrics["drawdown_usd"]),
        "rollback_reference": rollback_ref,
    }
    payload = encode(canonical)
    episode_id = checksum(payload.encode())
    lesson_key = checksum(f"{strategy}:{regime_tag}:{lesson}".encode())

    with closing(sqlite3.connect(resolved)) as db, db:
        existing = db.execute(
            "SELECT episode_id FROM episodes WHERE experiment_id = ?",
            (experiment_id,),
        ).fetchone()
        if existing is not None:
            return {"episode_id": existing[0], "inserted": False, "regime_tag": regime_tag}

        db.execute(
            """INSERT INTO episodes (
                episode_id, experiment_id, dataset_sha256, strategy, status,
                regime_tag, lesson, contradiction, prediction_mae, baseline_mae,
                net_pnl_usd, drawdown_usd, rollback_reference, created_utc, payload
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                episode_id,
                experiment_id,
                dataset_sha256,
                strategy,
                status,
                regime_tag,
                lesson,
                contradiction,
                pred.get("model_mae"),
                pred.get("baseline_mae"),
                str(challenger_metrics["net_pnl_usd"]),
                str(challenger_metrics["drawdown_usd"]),
                rollback_ref,
                timestamp,
                payload,
            ),
        )
        db.execute(
            """INSERT INTO lessons (
                lesson_key, strategy, regime_tag, lesson, occurrence_count,
                first_seen_utc, last_seen_utc, latest_episode_id
            ) VALUES (?, ?, ?, ?, 1, ?, ?, ?)
            ON CONFLICT(lesson_key) DO UPDATE SET
                occurrence_count = lessons.occurrence_count + 1,
                last_seen_utc = excluded.last_seen_utc,
                latest_episode_id = excluded.latest_episode_id""",
            (
                lesson_key,
                strategy,
                regime_tag,
                lesson,
                timestamp,
                timestamp,
                episode_id,
            ),
        )
    return {"episode_id": episode_id, "inserted": True, "regime_tag": regime_tag}


def sync_from_registry(memory_path: Path, registry_path: Path) -> list[dict]:
    """Read all experiments from a council registry and ingest them into memory."""
    _validate_external_path(memory_path, registry_path)
    reg_resolved = _validate_external_path(registry_path)
    with closing(sqlite3.connect(reg_resolved.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute("SELECT id, evidence FROM experiments ORDER BY id").fetchall()
    results = []
    for exp_id, evidence_json in rows:
        record = json.loads(evidence_json)
        results.append(ingest_experiment(memory_path, exp_id, record))
    return results


def museum_of_failures(memory_path: Path, *, strategy: str | None = None) -> list[dict]:
    """Return rejected or unvalidated episodes to prevent repeating failed hypotheses."""
    resolved = _validate_external_path(memory_path)
    query = (
        "SELECT episode_id, experiment_id, dataset_sha256, strategy, status, "
        "regime_tag, contradiction, rollback_reference "
        "FROM episodes WHERE status IN ('rejected', 'unvalidated')"
    )
    params: tuple = ()
    if strategy is not None:
        query += " AND strategy = ?"
        params = (strategy,)
    query += " ORDER BY created_utc ASC, episode_id ASC"
    with closing(sqlite3.connect(resolved.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute(query, params).fetchall()
    return [
        {
            "episode_id": r[0],
            "experiment_id": r[1],
            "dataset_sha256": r[2],
            "strategy": r[3],
            "status": r[4],
            "regime_tag": r[5],
            "contradiction": r[6],
            "rollback_reference": r[7],
        }
        for r in rows
    ]


def propose_next_hypothesis(
    memory_path: Path,
    strategy: str,
    dataset_sha256: str,
) -> dict:
    """Propose a research-only next step while blocking previously failed/unvalidated repeats."""
    failures = museum_of_failures(memory_path, strategy=strategy)
    matching = [f for f in failures if f["dataset_sha256"] == dataset_sha256]
    if matching:
        return {
            "strategy": strategy,
            "dataset_sha256": dataset_sha256,
            "decision": "blocked-repeat",
            "reason": f"prior {matching[-1]['status']} episode ({matching[-1]['regime_tag']}) recorded",
            "prior_episode_id": matching[-1]["episode_id"],
            "approval": "human-only",
            "active_strategy_changed": False,
            "limits_mutable": False,
        }
    return {
        "strategy": strategy,
        "dataset_sha256": dataset_sha256,
        "decision": "eligible-for-human-review",
        "reason": "no prior failure or unvalidated block on this dataset",
        "prior_episode_id": None,
        "approval": "human-only",
        "active_strategy_changed": False,
        "limits_mutable": False,
    }


def export_learning_summary(memory_path: Path) -> str:
    """Export deterministic Markdown summary with SHA-256 evidence traces."""
    resolved = _validate_external_path(memory_path)
    with closing(sqlite3.connect(resolved.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        episodes = db.execute(
            "SELECT episode_id, strategy, status, regime_tag, net_pnl_usd, drawdown_usd "
            "FROM episodes ORDER BY episode_id"
        ).fetchall()
        lessons = db.execute(
            "SELECT strategy, regime_tag, occurrence_count, lesson, latest_episode_id "
            "FROM lessons ORDER BY strategy, regime_tag"
        ).fetchall()

    lines = [
        "# AzworxQuant V6.1 — Continuous Learning Memory Summary",
        "",
        f"Schema: `{LEARNING_SCHEMA_VERSION}`",
        "",
        "## Episodes",
        "",
        "| Episode ID | Strategy | Status | Regime | Net P&L (USD) | Drawdown (USD) |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for ep_id, strat, status, regime, pnl, dd in episodes:
        lines.append(f"| `{ep_id[:12]}` | {strat} | {status} | {regime} | {pnl} | {dd} |")

    lines.extend(["", "## Consolidated Lessons", ""])
    for strat, regime, count, lesson, latest_ep in lessons:
        lines.append(
            f"- **{strat}** (`{regime}`, count={count}, evidence=`{latest_ep[:12]}`): {lesson}"
        )
    lines.append("")
    return "\n".join(lines)


class OfflineRuleCouncilProvider:
    """Deterministic fallback when no local LLM runtime (e.g. Ollama) is installed."""

    provider_id = "offline-rule-council-v1"

    def synthesize(self, role: str, context: dict) -> dict:
        return {
            "role": role,
            "provider": self.provider_id,
            "summary": f"{role} reviewed strategy={context.get('strategy')} status={context.get('status')}",
            "limits_mutable": False,
        }


def run_structured_council(
    memory_path: Path,
    experiment_id: str,
    record: dict,
    *,
    provider=None,
) -> dict:
    """Execute the 7-role structured research council and record the learning episode."""
    active_provider = provider or OfflineRuleCouncilProvider()
    roles = (
        "MacroAnalyst",
        "StructureAnalyst",
        "PredictionAnalyst",
        "RiskReviewer",
        "ChallengerProposer",
        "Evaluator",
        "ReflectionArchivist",
    )
    ctx = {
        "experiment_id": experiment_id,
        "strategy": record["propose"]["strategy_candidate"],
        "status": record["propose"]["status"],
        "dataset": record["record"]["dataset"],
    }
    opinions = [active_provider.synthesize(role, ctx) for role in roles]
    ingested = ingest_experiment(memory_path, experiment_id, record)
    return {
        "experiment_id": experiment_id,
        "provider": getattr(active_provider, "provider_id", "custom"),
        "roles_executed": len(opinions),
        "opinions": opinions,
        "episode": ingested,
    }


def run_learning_cycles(
    memory_path: Path,
    experiments: list[tuple[str, dict]],
    *,
    provider=None,
) -> list[dict]:
    """Run multiple continuous learning cycles across a sequence of experiments."""
    return [
        run_structured_council(memory_path, exp_id, rec, provider=provider)
        for exp_id, rec in experiments
    ]


def export_obsidian_vault(memory_path: Path, vault_dir: Path) -> dict:
    """Export an Obsidian-compatible Markdown vault with YAML frontmatter and wikilinks."""
    resolved_mem = _validate_external_path(memory_path)
    resolved_vault = _validate_external_path(vault_dir)
    episodes_dir = resolved_vault / "episodes"
    episodes_dir.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(resolved_mem.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        episodes = db.execute(
            "SELECT episode_id, experiment_id, dataset_sha256, strategy, status, "
            "regime_tag, lesson, contradiction, rollback_reference "
            "FROM episodes ORDER BY episode_id"
        ).fetchall()

    index_lines = [
        "---",
        f"schema: {LEARNING_SCHEMA_VERSION}",
        "tags: [azworxquant, v6-1, continuous-learning]",
        "---",
        "",
        "# AzworxQuant V6.1 — Learning Vault",
        "",
        "## Episodes",
        "",
    ]
    for ep_id, exp_id, ds_sha, strat, status, regime, lesson, contra, rollback in episodes:
        short_id = ep_id[:12]
        index_lines.append(f"- [[episodes/{short_id}|{strat} ({status}) — {regime}]]")
        ep_content = [
            "---",
            f"episode_id: {ep_id}",
            f"experiment_id: {exp_id}",
            f"strategy: {strat}",
            f"status: {status}",
            f"regime: {regime}",
            f"dataset_sha256: {ds_sha}",
            f"rollback_reference: {rollback}",
            "---",
            "",
            f"# Episode {short_id}",
            "",
            f"- **Lesson:** {lesson}",
            f"- **Contradiction:** {contra or 'None'}",
            f"- **Back to:** [[00_Index]]",
            "",
        ]
        (episodes_dir / f"{short_id}.md").write_text("\n".join(ep_content), encoding="utf-8")

    (resolved_vault / "00_Index.md").write_text("\n".join(index_lines) + "\n", encoding="utf-8")
    return {"vault_dir": str(resolved_vault), "episodes_exported": len(episodes)}


def measure_learning_performance(
    memory_path: Path,
    experiments: list[tuple[str, dict]],
) -> dict:
    """Measure latency and RSS memory footprint for continuous learning cycles."""
    import os
    import time
    import psutil

    proc = psutil.Process(os.getpid())
    rss_before_mb = proc.memory_info().rss / (1024 * 1024)
    t0 = time.perf_counter()
    results = run_learning_cycles(memory_path, experiments)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    rss_after_mb = proc.memory_info().rss / (1024 * 1024)
    return {
        "cycles": len(results),
        "elapsed_ms": round(elapsed_ms, 3),
        "rss_before_mb": round(rss_before_mb, 2),
        "rss_after_mb": round(rss_after_mb, 2),
    }
