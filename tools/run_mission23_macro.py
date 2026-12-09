"""Acquire one official BLS CPI series and its schedule into a local workspace."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from azworxquant.v6.macro_bls import capture, capture_revision, import_calendar, openbb_series, public_snapshot
from azworxquant.v6.terminal_jobs import controlled_root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("acquire", "read", "acquire-revision", "import-calendar", "export-openbb"))
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--calendar-file", type=Path, help="Reviewed original BLS CPI schedule HTML")
    parser.add_argument("--calendar-sha256", help="Expected SHA-256 of the reviewed file")
    parser.add_argument("--as-of", help="Required UTC knowledge cutoff for export-openbb")
    args = parser.parse_args()
    if args.action == "import-calendar":
        if not (args.calendar_file and args.calendar_sha256):
            parser.error("import-calendar requires --calendar-file and --calendar-sha256")
    elif args.calendar_file or args.calendar_sha256:
        parser.error("calendar options require import-calendar")
    if (args.action == "export-openbb") != bool(args.as_of):
        parser.error("--as-of is required for export-openbb and applies only to that action")
    folder = controlled_root(args.workspace)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = folder / "macro-bls.sqlite"
    try:
        if args.action == "acquire":
            result = capture(path)
        elif args.action == "acquire-revision":
            result = capture_revision(path)
        elif args.action == "import-calendar":
            result = import_calendar(path, args.calendar_file, args.calendar_sha256.lower())
        elif args.action == "export-openbb":
            result = openbb_series(path, args.as_of)
        else:
            result = public_snapshot(path, datetime.now(timezone.utc))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f"BLS acquisition or verification failed ({type(exc).__name__}): {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
