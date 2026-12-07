"""Deterministic Knowledge Graph and evidence-based retrieval for V6.1 Mission 08.

Adapts Graphify's evidence-trace concept using NetworkX (BSD-3-Clause) over
external SQLite episodic/semantic memory.
"""

from contextlib import closing
from pathlib import Path
import sqlite3

import networkx as nx

from azworxquant.v6.learning import _validate_external_path


def build_knowledge_graph(memory_path: Path) -> nx.DiGraph:
    """Build a directed knowledge graph from the external learning memory SQLite DB."""
    resolved = _validate_external_path(memory_path)
    graph = nx.DiGraph()
    with closing(sqlite3.connect(resolved.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        episodes = db.execute(
            "SELECT episode_id, experiment_id, dataset_sha256, strategy, status, "
            "regime_tag, lesson, contradiction, rollback_reference "
            "FROM episodes ORDER BY episode_id"
        ).fetchall()

    for ep_id, exp_id, ds_sha, strategy, status, regime, lesson, contra, rollback in episodes:
        ep_node = f"episode:{ep_id[:12]}"
        strat_node = f"strategy:{strategy}"
        ds_node = f"dataset:{ds_sha[:12]}"
        regime_node = f"regime:{regime}"

        graph.add_node(ep_node, kind="episode", episode_id=ep_id, experiment_id=exp_id, status=status)
        graph.add_node(strat_node, kind="strategy", name=strategy)
        graph.add_node(ds_node, kind="dataset", sha256=ds_sha)
        graph.add_node(regime_node, kind="regime", tag=regime)

        graph.add_edge(ep_node, strat_node, relation="evaluates")
        graph.add_edge(ep_node, ds_node, relation="uses_dataset")
        graph.add_edge(ep_node, regime_node, relation="classified_as")
        if rollback:
            rb_node = f"run:{rollback}"
            graph.add_node(rb_node, kind="rollback_reference", run_id=rollback)
            graph.add_edge(ep_node, rb_node, relation="rollback_to")
        if contra:
            c_node = f"contradiction:{ep_id[:12]}"
            graph.add_node(c_node, kind="contradiction", text=contra)
            graph.add_edge(ep_node, c_node, relation="records_contradiction")

    return graph


def retrieve_evidence(
    graph: nx.DiGraph,
    *,
    strategy: str | None = None,
    regime_tag: str | None = None,
) -> list[dict]:
    """Retrieve evidence-linked episodes matching strategy and/or regime_tag."""
    results = []
    for node, attrs in sorted(graph.nodes(data=True)):
        if attrs.get("kind") != "episode":
            continue
        neighbors = list(graph.successors(node))
        if strategy is not None and f"strategy:{strategy}" not in neighbors:
            continue
        if regime_tag is not None and f"regime:{regime_tag}" not in neighbors:
            continue
        results.append(
            {
                "node": node,
                "episode_id": attrs["episode_id"],
                "experiment_id": attrs["experiment_id"],
                "status": attrs["status"],
                "relations": sorted(
                    {"target": tgt, "relation": graph.edges[node, tgt]["relation"]}
                    for tgt in neighbors
                )
                if False
                else [
                    {"target": tgt, "relation": graph.edges[node, tgt]["relation"]}
                    for tgt in sorted(neighbors)
                ],
            }
        )
    return results
