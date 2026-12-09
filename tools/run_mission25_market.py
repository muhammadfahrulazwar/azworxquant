"""Capture one complete monthly archive or run the explicitly synthetic fixture."""
import argparse
import json
from pathlib import Path

from azworxquant.v6.market_captures import ingest
from azworxquant.v6.market_metadata import import_exchange_info
from azworxquant.v6.terminal_jobs import controlled_root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, type=Path)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--month")
    selection.add_argument("--exchange-info", type=Path)
    parser.add_argument("--sha256", help="SHA-256 of the reviewed exchangeInfo snapshot")
    parser.add_argument("--fixture", action="store_true")
    args = parser.parse_args()
    if args.exchange_info and (not args.sha256 or args.fixture):
        parser.error("exchange-info requires a reviewed SHA-256 and excludes --fixture")
    if args.month and args.sha256:
        parser.error("--sha256 applies to exchange-info only")
    root = controlled_root(args.workspace)
    root.mkdir(parents=True, mode=0o700, exist_ok=True)
    try:
        result = (import_exchange_info(root, args.exchange_info, args.sha256.lower()) if args.exchange_info
                  else ingest(root, args.month, fixture=args.fixture))
        print(json.dumps(result))
    except (ValueError, OSError, TypeError, KeyError, AttributeError) as exc:
        parser.exit(1, f"{type(exc).__name__}: {exc}\n")


if __name__ == "__main__":
    main()
