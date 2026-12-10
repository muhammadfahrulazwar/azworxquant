"""Export an allowlisted source snapshot from the private repository Git index."""

import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from check_release_privacy import issues

CI_REVIEW = "release/ci/reviewed-files.json"
ROOT_FILES = {".env.example", ".gitattributes", ".gitignore", ".python-version", "pyproject.toml"}
FIXTURES = {
    "forecast_lab_v1.json", "macro_development_v1.json", "research_aligned_v2.json", "strategy_lab_v1.json",
    "synthetic_btc_idr_1h.jsonl", "synthetic_xauusd_mission01.csv", "synthetic_xauusd_ticks.csv",
}
CONFIGS = {
    "ai_gateway.example.json", "ai_provider.example.json", "forecast_gateway.example.json",
    "macro_providers.example.json", "paper.toml", "research_gateway.mock.json",
}
TEMPLATES = {
    "release/README.md": "README.md",
    "release/SECURITY.md": "SECURITY.md",
    "release/THIRD_PARTY.md": "THIRD_PARTY.md",
    "release/hosted-ci.yml": ".github/workflows/synthetic-regression.yml",
    "release/PUBLIC_RELEASE_CHECKLIST.md": "PUBLIC_RELEASE_CHECKLIST.md",
}


def permitted(path):
    if path == "azworxquant/paper.toml":
        return True
    if path in ROOT_FILES or path.startswith("requirements-") and path.endswith(".txt") and "/" not in path:
        return True
    file = PurePosixPath(path)
    group = file.parts[0]
    if group == "fixtures":
        return len(file.parts) == 2 and file.name in FIXTURES
    if group == "configs":
        return len(file.parts) == 2 and file.name in CONFIGS
    if group in {"azworxquant", "tests", "tools"}:
        return (file.suffix in {".py", ".ps1", ".sh", ".css", ".html", ".js"}
                and file.name not in {"build_public_candidate.py", "self_hosted_ci.py"})
    return False


def git(*args):
    return subprocess.check_output(["git", *args])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New .zip path outside the checkout")
    parser.add_argument("--profile", choices=("release", "ci"), default="release")
    args = parser.parse_args()
    root = Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve()
    output = args.output.resolve()
    if output.suffix != ".zip" or output.is_relative_to(root):
        parser.error("select a new .zip path outside the private checkout")
    reviewed = json.loads(git("show", ":" + CI_REVIEW)) if args.profile == "ci" else None
    expected = ({entry["destination"] for entry in reviewed.values()}
                if reviewed is not None else set(TEMPLATES.values()))
    exported = {}
    for raw in git("ls-files", "--stage", "-z").split(b"\0"):
        if not raw:
            continue
        info, filename = raw.split(b"\t", 1)
        mode, object_id, stage = info.decode().split()
        path = filename.decode()
        if reviewed is not None:
            if path not in reviewed:
                continue
        elif path not in TEMPLATES and not permitted(path):
            continue
        if mode not in {"100644", "100755"} or stage != "0":
            raise SystemExit(f"Unsupported index entry: {path!r}")
        name = reviewed[path]["destination"] if reviewed is not None else TEMPLATES.get(path, path)
        relative = PurePosixPath(name)
        if (relative.is_absolute() or any(part in {".git", ".."} for part in relative.parts)
                or "\\" in name or not name or name in exported):
            raise SystemExit(f"Unsafe or duplicate destination: {name!r}")
        data = git("cat-file", "blob", object_id)
        if reviewed is not None and sha256(data).hexdigest() != reviewed[path]["sha256"]:
            raise SystemExit(f"Changed since review: {path!r}")
        data.decode("utf-8")
        if b"\0" in data or list(issues(name, data)):
            raise SystemExit(f"Privacy guard rejected {name!r}")
        exported[name] = (mode, data)
    if not expected <= exported.keys():
        raise SystemExit("Stage all reviewed files before exporting")
    if reviewed is not None:
        digests = {name: sha256(data).hexdigest() for name, (_, data) in exported.items()}
        exported["SNAPSHOT_SHA256.json"] = ("100644", (json.dumps(digests, sort_keys=True, indent=2) + "\n").encode())
    prefix = "azworxquant-ci/" if reviewed is not None else "azworxquant/"
    with ZipFile(output, "x", compression=ZIP_DEFLATED) as archive:
        for name, (mode, data) in sorted(exported.items()):
            member = ZipInfo(prefix + name)
            member.create_system = 3
            member.external_attr = int(mode, 8) << 16
            archive.writestr(member, data, compress_type=ZIP_DEFLATED)
    print(f"Exported {len(exported)} files")


if __name__ == "__main__":
    main()
