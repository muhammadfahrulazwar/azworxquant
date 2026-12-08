"""Capture one complete monthly archive or run the explicitly synthetic fixture."""
import argparse
import json
from pathlib import Path

from azworxquant.v6.market_captures import ingest
from azworxquant.v6.terminal_jobs import controlled_root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--month", required=True)
    parser.add_argument("--fixture", action="store_true")
    args = parser.parse_args()
    root = controlled_root(args.workspace)
    root.mkdir(parents=True, mode=0o700, exist_ok=True)
    try:
        print(json.dumps(ingest(root, args.month, fixture=args.fixture)))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{type(exc).__name__}: {exc}\n")


if __name__ == "__main__":
    main()
