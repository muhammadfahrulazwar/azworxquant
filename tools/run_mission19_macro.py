"""Run the offline macro demo or normalize an operator-cleared FRED export."""
import argparse
import json
from pathlib import Path
import sqlite3
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from azworxquant.v6.macro import DEMO_AS_OF, MacroLedger, fixture_rows, snapshot, utc
from azworxquant.v6.macro_providers import FredExportProvider, load_profiles
from azworxquant.v6.terminal_jobs import controlled_root, safe_file


def benchmark():
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "macro.sqlite"
        ledger = MacroLedger(path)
        before = perf_counter()
        rows = fixture_rows()
        normalized = perf_counter()
        ledger.publish(rows)
        published = perf_counter()
        elapsed = []
        for _ in range(100):
            start = perf_counter()
            report = snapshot(ledger.as_of(DEMO_AS_OF), DEMO_AS_OF)
            elapsed.append(perf_counter() - start)
        result = {
            "rows": len(rows), "query_samples": len(elapsed), "query_median_ms": median(elapsed) * 1000,
            "query_first_ms": elapsed[0] * 1000, "fixture_normalization_ms": (normalized - before) * 1000,
            "sqlite_publish_ms": (published - normalized) * 1000, "sqlite_bytes": path.stat().st_size,
            "eligible": report["completeness"]["eligible"],
        }
    try:
        import resource
    except ImportError:
        pass
    else:
        import sys
        units = 1 if sys.platform == "darwin" else 1024
        result["peak_rss_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * units
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    tasks = parser.add_subparsers(dest="action", required=True)
    demo = tasks.add_parser("demo")
    demo.add_argument("--as-of", default=DEMO_AS_OF.isoformat())
    tasks.add_parser("benchmark")
    ingest = tasks.add_parser("import-fred")
    ingest.add_argument("--config", type=Path, required=True)
    ingest.add_argument("--profile", required=True)
    ingest.add_argument("--indicator", required=True)
    ingest.add_argument("--acquired", required=True)
    ingest.add_argument("--export", type=Path, required=True)
    ingest.add_argument("--workspace", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == "benchmark":
            result = benchmark()
        elif args.action == "demo":
            instant = utc(args.as_of)
            with TemporaryDirectory() as tmp:
                ledger = MacroLedger(Path(tmp) / "macro.sqlite")
                ledger.publish(fixture_rows())
                result = snapshot(ledger.as_of(instant), instant)
        else:
            profiles = {p.id: p for p in load_profiles(args.config)}
            provider = FredExportProvider(profiles[args.profile], args.export,
                                         indicator=args.indicator, acquired=utc(args.acquired))
            rows = provider.observations(args.indicator)
            root = controlled_root(args.workspace)
            root.mkdir(parents=True, exist_ok=True)
            path = root / "macro-import.sqlite"
            if path.exists() or path.is_symlink():
                safe_file(root, path.name)
            MacroLedger(path).publish(rows)
            result = {"normalized": len(rows), "point_in_time_eligible": 0, "requests": 0}
    except (KeyError, TypeError, ValueError, OSError, sqlite3.Error):
        parser.error("invalid macro parameters, export, or permitted local workspace")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
