"""Read content-addressed synthetic analytical benchmark evidence without CLI tooling."""
import json
from pathlib import Path

from azworxquant.market_data.core import checksum
from azworxquant.v6.analytical_ticks import GENERATOR


def read_benchmark(path):
    path = Path(path).resolve()
    with path.open("rb") as handle:
        raw = handle.read(256 * 1024 + 1)
    if len(raw) > 256 * 1024 or path.name != "benchmark-" + checksum(raw) + ".json":
        raise ValueError("benchmark evidence checksum mismatch")
    report = json.loads(raw)
    if report.get("schema") != 1 or report.get("generator") != GENERATOR or report.get("synthetic") is not True:
        raise ValueError("expected a synthetic benchmark report")
    return report
