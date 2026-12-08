"""Generate RC10 native admission evidence bound to the AUDITED REBUILT wheel.

Two different wheels exist and must not be confused:
  * reference wheel: the PyPI nautilus_trader 2.0.0rc10 wheel pinned in requirements-v6-rc10.txt. It
    served earlier fixture work and is recorded here only as `reference_wheel_sha256`. It is never admitted.
  * reviewed wheel: the wheel rebuilt by the v6-native-review workflow (maturin, locked Cargo, serde_json
    patch) after the publication-age deadline. Evidence binds to THIS artifact and to the binary installed
    from it.

Run INSIDE the venv where the reviewed wheel was installed (CPython 3.13 Linux x86-64). The tool only hashes
and cross-checks artifacts; it never builds, installs or downloads, and it never writes
docs/v6/NATIVE_ADMISSION_PIN.json. A human reviews the evidence and then commits the pin.

Inputs
  --build-evidence-dir  the downloaded `v6-native-candidate-evidence` artifact (wheel-sha256.txt, source.txt,
                        source.patch, Cargo.lock, source-sbom.cdx.json, source-osv.json, candidate-parity.txt)
  --wheel               the reviewed wheel inside that artifact
  --reviewed-by / --reviewed-at   human reviewer identity and UTC time (never defaulted)
  --parity-v1 / --parity-rc10     outputs of `python -m tools.v6_compare_rc10 --collect v1|rc10`
"""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from importlib import metadata
import json
from pathlib import Path
import re
from zipfile import ZipFile
from azworxquant.contracts import canonical_json, parse_utc
from azworxquant.v6 import admission

REQUIREMENTS = Path(__file__).resolve().parents[1] / "requirements-v6-rc10.txt"


def reference_wheel_hash(requirements: Path = REQUIREMENTS) -> str:
    match = re.search(r"nautilus_trader==2\.0\.0rc10\s*\\?\s*--hash=sha256:([0-9a-f]{64})",
                      requirements.read_text(encoding="utf-8"))
    if not match:
        raise ValueError("reference RC10 wheel pin not found")
    return match.group(1)


def _digest(path: Path) -> str:
    return sha256(Path(path).read_bytes()).hexdigest()


def _normalized(results: dict) -> dict:
    return {name: {k: v for k, v in row.items() if k != "engine"} for name, row in results.items()}


def parity(v1_path: Path, rc10_path: Path, candidate_text: str) -> dict:
    v1, rc10 = (_normalized(json.loads(Path(p).read_text(encoding="utf-8"))) for p in (v1_path, rc10_path))
    if not v1 or v1 != rc10:
        raise ValueError("V1 and RC10 fixture results differ; parity not shown")
    if "parity verified" not in candidate_text:
        raise ValueError("build artifact lacks the workflow parity line; parity not shown")
    return {"result": "PASS", "strategies": admission.STRATEGIES, "scenarios": sorted(v1),
            "baseline_sha256": sha256(canonical_json(v1)).hexdigest(),
            "rc10_sha256": sha256(canonical_json(rc10)).hexdigest()}


def build(*, build_dir: Path, wheel: Path, reviewed_by: str, reviewed_at: str,
          parity_v1: Path, parity_rc10: Path, distribution=None, reference_hash=None) -> dict:
    build_dir, wheel = Path(build_dir), Path(wheel)
    wheel_hash = _digest(wheel)
    listed = {}
    for line in (build_dir / "wheel-sha256.txt").read_text(encoding="utf-8").splitlines():
        digest, _, name = line.strip().partition("  ")
        listed[Path(name.lstrip("*")).name] = digest
    if listed.get(wheel.name) != wheel_hash:
        raise ValueError("wheel hash is not the one recorded by the reviewed build")
    reference = reference_hash or reference_wheel_hash()
    if wheel_hash == reference:
        raise ValueError("the PyPI reference wheel cannot be admitted; the audited rebuild is required")
    rev = (build_dir / "source.txt").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"[0-9a-f]{40}", rev):
        raise ValueError("upstream revision must be 40 hex characters")
    if not reviewed_by.strip():
        raise ValueError("reviewer identity is required")
    parse_utc(reviewed_at)
    dist = distribution or metadata.distribution("nautilus_trader")
    if dist.version != admission.RC10_VERSION:
        raise ValueError("installed engine is not RC10")
    tags = [line.split(":", 1)[1].strip() for line in (dist.read_text("WHEEL") or "").splitlines()
            if line.startswith("Tag:")]
    if len(tags) != 1 or not admission._tag_matches_host(tags[0], admission.host_target()):
        raise ValueError("installed WHEEL tag does not match this host")
    with ZipFile(wheel) as archive:
        tag_lines = [l for l in archive.read(next(n for n in archive.namelist() if n.endswith(".dist-info/WHEEL"))
                                              ).decode().splitlines() if l.startswith("Tag:")]
        if [l.split(":", 1)[1].strip() for l in tag_lines] != tags:
            raise ValueError("installed WHEEL tag differs from the reviewed wheel")
        members = {name: sha256(archive.read(name)).hexdigest() for name in archive.namelist()
                   if name.lower().endswith((".so", ".pyd", ".dylib"))}
    record_hash = admission.installed_integrity(dist)
    binaries = []
    for line in (dist.read_text("RECORD") or "").splitlines():
        path = line.rsplit(",", 2)[0]
        if path.lower().endswith((".so", ".pyd", ".dylib")):
            installed = _digest(Path(dist.locate_file(path)))
            if members.get(path) != installed:
                raise ValueError(f"installed binary does not match the reviewed wheel: {path}")
            binaries.append({"path": path, "sha256": installed, "wheel_member_sha256": members[path]})
    if not binaries:
        raise ValueError("no native binaries found in installed RECORD")
    sbom = json.loads((build_dir / "source-sbom.cdx.json").read_text(encoding="utf-8"))
    unresolved = sum(1 for c in sbom.get("components", []) for p in c.get("properties", [])
                     if p.get("name") == "aq:license-expression" and p.get("value") == "UNRESOLVED")
    osv = json.loads((build_dir / "source-osv.json").read_text(encoding="utf-8"))
    findings = sum(len(item.get("advisories", [])) for item in osv)
    return {
        "schema": "mission-14-native-admission-evidence-v2",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "native_build": {"verified": True, "build_kind": "audited-rebuild", "version": admission.RC10_VERSION,
                         "wheel_sha256": wheel_hash, "reference_wheel_sha256": reference, "upstream_rev": rev,
                         "source_patch_sha256": _digest(build_dir / "source.patch"),
                         "cargo_lock_sha256": _digest(build_dir / "Cargo.lock")},
        "dependency_security": {"osv_findings": findings, "unresolved_licenses": unresolved,
                                "sbom_sha256": _digest(build_dir / "source-sbom.cdx.json"),
                                "reviewed_by": reviewed_by, "reviewed_at": reviewed_at},
        "installed_wheel": {"wheel_sha256": wheel_hash, "record_sha256": record_hash, "wheel_tag": tags[0],
                            "binaries": sorted(binaries, key=lambda b: b["path"])},
        "parity": parity(parity_v1, parity_rc10, (build_dir / "candidate-parity.txt").read_text(encoding="utf-8")),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("build-evidence-dir", "wheel", "parity-v1", "parity-rc10", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    for name in ("reviewed-by", "reviewed-at"):
        parser.add_argument(f"--{name}", required=True)
    args = parser.parse_args(argv)
    evidence = build(build_dir=args.build_evidence_dir, wheel=args.wheel, reviewed_by=args.reviewed_by,
                     reviewed_at=args.reviewed_at, parity_v1=args.parity_v1, parity_rc10=args.parity_rc10)
    body = (json.dumps(evidence, indent=2, sort_keys=True) + "\n").encode()
    args.output.write_bytes(body)
    print(json.dumps({"evidence": str(args.output), "evidence_sha256": sha256(body).hexdigest(),
                      "next": "Human review, then commit docs/v6/NATIVE_ADMISSION_PIN.json with this hash. "
                              "This tool does not create the pin."}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
