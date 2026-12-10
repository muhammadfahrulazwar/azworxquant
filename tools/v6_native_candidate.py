"""Prepare a review-only native build and report its resolved source dependency graph."""
import json
from pathlib import Path
import re
import sys

from v6_native_validation import CHECKSUM, PIN


def prepare(root, evidence):
    path = root / "Cargo.toml"
    source, count = re.subn(r'(serde_json = \{ version = ")1\.0\.154(")',
                            r'\g<1>1.0.157\2', path.read_text())
    if count != 1:
        raise ValueError("unexpected workspace serde_json pin")
    path.write_text(source)
    path = root / "Cargo.lock"
    original = (
        'name = "serde_json"\n'
        'version = "1.0.154"\n'
        'source = "registry+https://github.com/rust-lang/crates.io-index"\n'
        'checksum = "e7e9cc8b1b85264074fbcc02a88680c4096b1e47df8f739dceb03bf482f04bd6"\n'
    )
    locked = path.read_text()
    if locked.count(original) != 1:
        raise ValueError("unexpected upstream serde_json lock entry")
    pinned = original.replace('"1.0.154"', f'"{PIN}"').replace(
        "e7e9cc8b1b85264074fbcc02a88680c4096b1e47df8f739dceb03bf482f04bd6", CHECKSUM
    )
    path.write_text(locked.replace(original, pinned))
    path = root / "python/pyproject.toml"
    source, count = re.subn(r'(?ms)(^\[tool\.maturin\].*?^features = )\[.*?^\]',
                           r'\1["extension-module", "arrow", "high-precision"]', path.read_text())
    if count != 1:
        raise ValueError("unexpected maturin feature declaration")
    path.write_text(source)
    (evidence / "scope.txt").write_text("Review only; no historical data or engine admission.\n")


def inventory(evidence):
    data = json.loads((evidence / "cargo-metadata.json").read_text())
    packages = {item["id"]: item for item in data["packages"]}
    nodes = {item["id"]: item for item in data["resolve"]["nodes"]}
    pending = [next(key for key, value in packages.items() if value["name"] == "nautilus-pyo3")]
    seen = set()
    while pending:
        key = pending.pop()
        if key in seen:
            continue
        seen.add(key)
        pending.extend(dep["pkg"] for dep in nodes[key]["deps"]
                       if any(kind["kind"] != "dev" for kind in dep["dep_kinds"]))
    closure = [{name: packages[key][name] for name in ("name", "version", "source", "license")}
               | {"features": nodes[key]["features"]} for key in sorted(seen)]
    (evidence / "source-closure.json").write_text(json.dumps(closure, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "--inventory":
        inventory(Path(sys.argv[2]))
    else:
        prepare(Path(sys.argv[1]), Path(sys.argv[2]))
