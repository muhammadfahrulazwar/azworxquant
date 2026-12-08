"""Acquire one official BLS CPI series and its schedule into a local workspace."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from azworxquant.v6.macro_bls import capture, capture_revision, public_snapshot
from azworxquant.v6.terminal_jobs import controlled_root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("acquire", "read", "acquire-revision"))
    parser.add_argument("--workspace", required=True, type=Path)
    args = parser.parse_args()
    folder = controlled_root(args.workspace)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = folder / "macro-bls.sqlite"
    try:
        if args.action == "acquire":
            result = capture(path)
        elif args.action == "acquire-revision":
            result = capture_revision(path)
        else:
            result = public_snapshot(path, datetime.now(timezone.utc))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f"BLS acquisition or verification failed ({type(exc).__name__}): {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
