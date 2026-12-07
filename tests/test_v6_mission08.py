"""Tests for V6.1 Mission 08 — Intelligence, Memory & Continuous Learning Integration."""

from pathlib import Path
import tempfile
import unittest

from azworxquant.v6.learning import (
    export_learning_summary,
    ingest_experiment,
    museum_of_failures,
    propose_next_hypothesis,
)
from azworxquant.v6.tick_import import REPO


def _sample_record(
    *,
    strategy: str = "S2",
    status: str = "unvalidated",
    dataset: str = "abc123",
    model_mae: float | None = 0.1998,
    baseline_mae: float | None = 0.2429,
    net_pnl: str = "1.25",
    drawdown: str = "0.50",
) -> dict:
    return {
        "workflow": "deterministic",
        "evaluator": "holdout-net-pnl-and-drawdown-v2",
        "observe": {
            "run": "run-dev-1",
            "structures": 25,
            "prediction": {
                "forecasts": 22,
                "resolved": 21,
                "model_mae": model_mae,
                "baseline_mae": baseline_mae,
            },
        },
        "record": {
            "champion": "run-s0",
            "challenger": "run-s2",
            "dataset": dataset,
        },
        "evaluate": {
            "champion": {"net_pnl_usd": "0.00", "drawdown_usd": "0.00"},
            "challenger": {"net_pnl_usd": net_pnl, "drawdown_usd": drawdown},
        },
        "reflect": {
            "lesson": "Require authorized unseen data and matched baselines.",
            "contradiction": "Lower forecast error does not authorize strategy promotion.",
        },
        "propose": {"strategy_candidate": strategy, "status": status},
        "validate": {
            "reason": "synthetic evidence",
            "approval": "human-only",
            "active_strategy_changed": False,
            "rollback_reference": "run-s0",
        },
        "risk": {"rejections": 0, "limits_mutable": False},
    }


class TestMission08Learning(unittest.TestCase):
    def test_memory_store_rejects_repo_path(self) -> None:
        inside = REPO / "evidence" / "learning_memory.sqlite"
        with self.assertRaises(ValueError):
            ingest_experiment(inside, "exp-1", _sample_record())

    def test_idempotent_ingestion_and_divergence_classification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mem = Path(tmp) / "memory.sqlite"
            rec = _sample_record()
            first = ingest_experiment(mem, "exp-001", rec, created_utc="2026-12-07T12:00:00Z")
            second = ingest_experiment(mem, "exp-001", rec, created_utc="2026-12-07T12:05:00Z")

            self.assertTrue(first["inserted"])
            self.assertFalse(second["inserted"])
            self.assertEqual(first["episode_id"], second["episode_id"])
            self.assertEqual(first["regime_tag"], "forecast-vs-pnl-divergence")

    def test_museum_of_failures_blocks_repeat_hypothesis(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mem = Path(tmp) / "memory.sqlite"
            ingest_experiment(mem, "exp-002", _sample_record(status="rejected", dataset="ds-1"))

            failures = museum_of_failures(mem, strategy="S2")
            self.assertEqual(len(failures), 1)
            self.assertEqual(failures[0]["rollback_reference"], "run-s0")

            blocked = propose_next_hypothesis(mem, "S2", "ds-1")
            self.assertEqual(blocked["decision"], "blocked-repeat")
            self.assertEqual(blocked["approval"], "human-only")
            self.assertFalse(blocked["active_strategy_changed"])
            self.assertFalse(blocked["limits_mutable"])

            eligible = propose_next_hypothesis(mem, "S2", "ds-2")
            self.assertEqual(eligible["decision"], "eligible-for-human-review")
            self.assertFalse(eligible["active_strategy_changed"])

    def test_export_learning_summary_contains_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mem = Path(tmp) / "memory.sqlite"
            res = ingest_experiment(mem, "exp-003", _sample_record())
            md = export_learning_summary(mem)
            self.assertIn("Continuous Learning Memory Summary", md)
            self.assertIn(res["episode_id"][:12], md)
            self.assertIn("forecast-vs-pnl-divergence", md)

    def test_knowledge_graph_and_evidence_retrieval(self) -> None:
        from azworxquant.v6.knowledge_graph import build_knowledge_graph, retrieve_evidence

        with tempfile.TemporaryDirectory() as tmp:
            mem = Path(tmp) / "memory.sqlite"
            ingest_experiment(mem, "exp-kg-1", _sample_record(strategy="S2", status="unvalidated"))
            graph = build_knowledge_graph(mem)
            hits = retrieve_evidence(graph, strategy="S2", regime_tag="forecast-vs-pnl-divergence")
            self.assertEqual(len(hits), 1)
            self.assertEqual(hits[0]["experiment_id"], "exp-kg-1")

    def test_multi_cycle_council_obsidian_vault_and_perf(self) -> None:
        from azworxquant.v6.learning import (
            export_obsidian_vault,
            measure_learning_performance,
        )

        with tempfile.TemporaryDirectory() as tmp:
            mem = Path(tmp) / "memory.sqlite"
            vault = Path(tmp) / "vault"
            experiments = [
                ("exp-c1", _sample_record(strategy="S2", status="unvalidated", dataset="ds-a")),
                ("exp-c2", _sample_record(strategy="S1", status="rejected", dataset="ds-b")),
            ]
            perf = measure_learning_performance(mem, experiments)
            self.assertEqual(perf["cycles"], 2)
            self.assertGreaterEqual(perf["elapsed_ms"], 0.0)
            self.assertGreater(perf["rss_after_mb"], 0.0)

            exported = export_obsidian_vault(mem, vault)
            self.assertEqual(exported["episodes_exported"], 2)
            index_md = (vault / "00_Index.md").read_text(encoding="utf-8")
            self.assertIn("[[episodes/", index_md)


if __name__ == "__main__":
    unittest.main()
