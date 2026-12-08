"""Poll BLS once within the official release window with a durable budget."""
import argparse
import json
from pathlib import Path

from azworxquant.v6.prospective_cpi import poll
from azworxquant.v6.terminal_jobs import controlled_root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--period", required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(poll(controlled_root(args.workspace) / "macro-bls.sqlite", args.period), indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{type(exc).__name__}: {exc}\n")


if __name__ == "__main__":
    main()
