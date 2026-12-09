"""Generate a sealed, offline CPU forecast artifact on the aligned development timeline."""
import argparse
from pathlib import Path
import subprocess
import sys
from time import perf_counter

from azworxquant.v6 import research_evidence as evidence, strategy_lab as lab
from azworxquant.v6.ledger import encode
from azworxquant.v6.orchestrator import prepare_market
from azworxquant.v6.prediction import chronos
from tools.run_mission16_forecast import block_network


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    revision = subprocess.check_output(["git", "-C", str(args.source), "rev-parse", "HEAD"], text=True).strip()
    dirty = subprocess.check_output(["git", "-C", str(args.source), "status", "--porcelain"], text=True)
    if revision != evidence.CHRONOS_SOURCE or dirty:
        parser.error("the pinned Chronos source checkout must be clean")
    sys.path.insert(0, str((args.source / "src").resolve()))
    sys.addaudithook(block_network)
    start = perf_counter()
    predictor = chronos(args.model)
    cold = perf_counter() - start
    _, sessions = lab.fixture()
    payload = evidence.chronos_payload(prepare_market(sessions[0]), predictor, perf_counter)
    payload["cold_start_seconds"] = cold
    payload["peak_rss_bytes"] = lab.peak_memory()
    with args.output.open("x", encoding="utf-8") as output:
        output.write(encode({"payload": payload, "sha256": lab.digest(payload)}) + "\n")
    print(encode(evidence.chronos_report(args.output.absolute(), prepare_market(sessions[0]))))


if __name__ == "__main__":
    main()
