"""Local, offline commands; no venue or order connection."""
import argparse
from importlib.resources import as_file, files
import json
import os
from pathlib import Path
import sys
from . import __version__
from .config import load_config
from .replay import replay


def main() -> int:
    p = argparse.ArgumentParser(prog="azworxquant")
    p.add_argument("--config", type=Path, default=None)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor")
    rp = sub.add_parser("replay")
    rp.add_argument("file", type=Path)
    args = p.parse_args()
    try:
        if args.config is not None or os.path.lexists("configs"):
            # Retain checkout/CWD config precedence; never fall back after a failed explicit load.
            cfg = load_config(args.config if args.config is not None else Path("configs/paper.toml"))
        else:
            with as_file(files("azworxquant").joinpath("paper.toml")) as default_config:
                cfg = load_config(default_config)
        result = ({"version": __version__, "mode": cfg["mode"], "scope": cfg["symbol"],
                   "execution": "not_implemented", "network": "offline", "status": "foundation"}
                  if args.command == "doctor" else replay(args.file))
    except (OSError, ValueError) as exc:
        print(f"HALTED: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
