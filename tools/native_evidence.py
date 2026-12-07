"""Generate RC10 native admission evidence from artifacts produced in the isolated Linux RC10 venv.

Run this INSIDE the RC10 environment (CPython 3.13 Linux x86-64) after the owner-approved
build/install, so that the installed distribution, wheel tag and binaries are the real target.
The tool only hashes and cross-checks artifacts; it never builds, installs or downloads, and it
never writes docs/v6/NATIVE_ADMISSION_PIN.json. A human reviews the evidence file and, only
then, commits the pin containing its SHA-256.

Inputs
  --wheel               the downloaded nautilus_trader wheel (hash must equal requirements-v6-rc10.txt)
  --upstream-rev        40-hex upstream source revision of the reviewed build
  --sbom                CycloneDX SBOM file for the reviewed closure
  --security-report     JSON {"osv_findings": int, "unresolved_licenses": int}
  --reviewed-by / --reviewed-at   human reviewer identity and UTC timestamp (never defaulted)
  --parity-v1 / --parity-rc10     outputs of `python -m tools.v6_compare_rc10 --collect v1|rc10`
"""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from importlib import metadata
import json
from pathlib import Path
import re
from azworxquant.contracts import canonical_json, parse_utc
from azworxquant.v6 import admission

REQUIREMENTS = Path(__file__).resolve().parents[1] / "requirements-v6-rc10.txt"


def pinned_wheel_hash(requirements: Path = REQUIREMENTS) -> str:
    match = re.search(r"nautilus_trader==2\.0\.0rc10\s*\\?\s*--hash=sha256:([0-9a-f]{64})",
                      requirements.read_text(encoding="utf-8"))
    if not match:
        raise ValueError("RC10 wheel pin not found")
    return match.group(1)


def _normalized(results: dict) -> dict:
    # The engine label legitimately differs; every economic field must match.
    return {name: {k: v for k, v in row.items() if k != "engine"} for name, row in results.items()}


def parity(v1_path: Path, rc10_path: Path) -> dict:
    v1, rc10 = (_normalized(json.loads(Path(p).read_text(encoding="utf-8"))) for p in (v1_path, rc10_path))
    if v1 != rc10 or not v1:
        raise ValueError("V1 and RC10 fixture results differ; parity not shown")
    digest = sha256(canonical_json(v1)).hexdigest()
    return {"result": "PASS", "strategies": admission.STRATEGIES, "scenarios": sorted(v1),
            "baseline_sha256": digest, "rc10_sha256": sha256(canonical_json(rc10)).hexdigest()}


def build(*, wheel: Path, upstream_rev: str, sbom: Path, security_report: Path, reviewed_by: str,
          reviewed_at: str, parity_v1: Path, parity_rc10: Path, distribution=None) -> dict:
    wheel_hash = sha256(Path(wheel).read_bytes()).hexdigest()
    if wheel_hash != pinned_wheel_hash():
        raise ValueError("wheel hash differs from requirements-v6-rc10.txt pin")
    if not re.fullmatch(r"[0-9a-f]{40}", upstream_rev):
        raise ValueError("upstream revision must be 40 hex characters")
    if not reviewed_by.strip():
        raise ValueError("reviewer identity is required")
    parse_utc(reviewed_at)
    dist = distribution or metadata.distribution("nautilus_trader")
    if dist.version != admission.RC10_VERSION:
        raise ValueError("installed engine is not RC10")
    host = admission.host_target()
    tags = [line.split(":", 1)[1].strip() for line in (dist.read_text("WHEEL") or "").splitlines()
            if line.startswith("Tag:")]
    if len(tags) != 1 or not admission._tag_matches_host(tags[0], host):
        raise ValueError("installed WHEEL tag does not match this host")
    record_hash = admission.installed_integrity(dist)
    binaries = []
    for line in (dist.read_text("RECORD") or "").splitlines():
        path = line.rsplit(",", 2)[0]
        if path.lower().endswith((".so", ".pyd", ".dylib")):
            binaries.append({"path": path, "sha256": sha256(Path(dist.locate_file(path)).read_bytes()).hexdigest()})
    if not binaries:
        raise ValueError("no native binaries found in installed RECORD")
    report = json.loads(Path(security_report).read_text(encoding="utf-8"))
    return {
        "schema": "mission-14-native-admission-evidence-v1",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "native_build": {"verified": True, "version": admission.RC10_VERSION, "wheel_sha256": wheel_hash,
                         "upstream_rev": upstream_rev},
        "dependency_security": {"osv_findings": report["osv_findings"],
                                "unresolved_licenses": report["unresolved_licenses"],
                                "sbom_sha256": sha256(Path(sbom).read_bytes()).hexdigest(),
                                "reviewed_by": reviewed_by, "reviewed_at": reviewed_at},
        "installed_wheel": {"wheel_sha256": wheel_hash, "record_sha256": record_hash,
                            "wheel_tag": tags[0], "binaries": sorted(binaries, key=lambda b: b["path"])},
        "parity": parity(parity_v1, parity_rc10),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("wheel", "sbom", "security-report", "parity-v1", "parity-rc10", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    for name in ("upstream-rev", "reviewed-by", "reviewed-at"):
        parser.add_argument(f"--{name}", required=True)
    args = parser.parse_args(argv)
    evidence = build(wheel=args.wheel, upstream_rev=args.upstream_rev, sbom=args.sbom,
                     security_report=args.security_report, reviewed_by=args.reviewed_by,
                     reviewed_at=args.reviewed_at, parity_v1=args.parity_v1, parity_rc10=args.parity_rc10)
    body = (json.dumps(evidence, indent=2, sort_keys=True) + "\n").encode()
    args.output.write_bytes(body)
    print(json.dumps({"evidence": str(args.output), "evidence_sha256": sha256(body).hexdigest(),
                      "next": "Human review, then commit docs/v6/NATIVE_ADMISSION_PIN.json with this hash. "
                              "This tool does not create the pin."}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
