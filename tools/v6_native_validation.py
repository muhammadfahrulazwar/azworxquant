"""Build evidence checks for the isolated RC10 candidate."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile
import tomllib
from urllib.request import Request, urlopen
from zipfile import ZipFile

PIN = "1.0.157"
CHECKSUM = "debc07d7854b58dfc9e9b75c1ed833dbc8fa7e5a1458fc0c7e33d217567eb9cc"
PUBLISHED = datetime.fromisoformat("2026-12-07T03:08:15.108030+00:00")
ELIGIBLE = PUBLISHED + timedelta(days=3)
IMPLIED_VOL_LICENSE_SHA256 = "78be2e81200c02372a841027e71a117b377e42318f801e3f60c1cd1b6a87b1db"


def age():
    with urlopen("https://index.crates.io/se/rd/serde_json", timeout=20) as response:
        item = next(json.loads(row) for row in response
                    if json.loads(row)["vers"] == PIN)
    stamp = datetime.fromisoformat(item["pubtime"].replace("Z", "+00:00"))
    if item["yanked"] or item["cksum"] != CHECKSUM or stamp != PUBLISHED.replace(microsecond=0):
        raise ValueError("registry publication identity differs from reviewed pin")
    if datetime.now(timezone.utc) < ELIGIBLE:
        print(f"Publication-age gate closed until {ELIGIBLE.isoformat()}")
        raise SystemExit(3)
    print(f"Publication-age preflight passed: {ELIGIBLE.isoformat()}")


def verified_implied_vol_license(locked, evidence):
    """Resolve the exact license file identified as MIT in upstream deny.toml."""
    name, version = "implied-vol", "2.1.0"
    (package,) = (row for row in locked if row["name"] == name and row["version"] == version)
    if package["source"] != "registry+https://github.com/rust-lang/crates.io-index":
        raise ValueError("unexpected implied-vol registry")
    url = f"https://static.crates.io/crates/{name}/{name}-{version}.crate"
    with urlopen(url, timeout=30) as response:
        body = response.read(2 * 1024 * 1024 + 1)
    if len(body) > 2 * 1024 * 1024 or sha256(body).hexdigest() != package["checksum"]:
        raise ValueError("implied-vol source checksum mismatch")
    with tarfile.open(fileobj=BytesIO(body), mode="r:gz") as archive:
        member = archive.getmember(f"{name}-{version}/LICENSE")
        if not member.isfile() or member.size > 16 * 1024:
            raise ValueError("unexpected implied-vol license member")
        license_file = archive.extractfile(member)
        if license_file is None:
            raise ValueError("missing implied-vol license file")
        with license_file:
            license_text = license_file.read()
    if sha256(license_text).hexdigest() != IMPLIED_VOL_LICENSE_SHA256:
        raise ValueError("implied-vol license checksum mismatch")
    (evidence / "implied-vol-2.1.0-LICENSE").write_bytes(license_text)
    return {"name": "aq:license-file-sha256", "value": IMPLIED_VOL_LICENSE_SHA256}


def audit(evidence):
    def locked(name):
        with (evidence / name).open("rb") as stream:
            return tomllib.load(stream)["package"]

    before, after = locked("Cargo.baseline.lock"), locked("Cargo.lock")
    selected = [item for item in after if item["name"] == "serde_json"]
    if len(selected) != 1 or selected[0]["version"] != PIN or selected[0]["checksum"] != CHECKSUM:
        raise ValueError("resolved serde_json differs from reviewed pin")
    canonical = lambda rows: Counter(json.dumps(row, sort_keys=True) for row in rows
                                     if row["name"] != "serde_json")
    if canonical(before) != canonical(after):
        raise ValueError("Cargo.lock changed beyond the reviewed serde_json update")
    closure = json.loads((evidence / "source-closure.json").read_text())
    root = next(item for item in closure if item["name"] == "nautilus-pyo3")
    if set(root["features"]) != {"extension-module", "arrow", "high-precision"}:
        raise ValueError(f"unexpected root build features: {root['features']}")
    packages = []
    registry = []
    for row in closure:
        license_expression = row["license"] or "UNRESOLVED"
        component = {"type": "library", "name": row["name"], "version": row["version"],
                     "properties": [{"name": "aq:features", "value": ",".join(row["features"])},
                                    {"name": "aq:license-expression", "value": license_expression}]}
        if (row["name"], row["version"], row["source"]) == (
                "implied-vol", "2.1.0", "registry+https://github.com/rust-lang/crates.io-index"):
            component["properties"].append(verified_implied_vol_license(after, evidence))
            component["properties"][1]["value"] = "MIT"
        packages.append(component)
        if (row["source"] or "").startswith("registry+"):
            component["purl"] = f"pkg:cargo/{row['name']}@{row['version']}"
            registry.append(row)
    (evidence / "source-sbom.cdx.json").write_text(json.dumps(
        {"bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1, "components": packages}, indent=2))
    findings = []
    for index in range(0, len(registry), 80):
        batch = registry[index:index + 80]
        query = {"queries": [{"package": {"name": row["name"], "ecosystem": "crates.io"},
                             "version": row["version"]} for row in batch]}
        request = Request("https://api.osv.dev/v1/querybatch", data=json.dumps(query).encode(),
                          headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=30) as response:
            output = json.load(response)["results"]
        for row, result in zip(batch, output, strict=True):
            findings.append({"name": row["name"], "version": row["version"],
                             "advisories": [item["id"] for item in result.get("vulns", [])]})
    (evidence / "source-osv.json").write_text(json.dumps(findings, indent=2))


def wheel_check(path):
    import nautilus_trader._libnautilus as native

    installed = Path(native.__file__)
    with ZipFile(path) as archive:
        matching = [name for name in archive.namelist()
                    if Path(name).name == installed.name and name.startswith("nautilus_trader/")]
        if len(matching) != 1 or sha256(archive.read(matching[0])).digest() != sha256(installed.read_bytes()).digest():
            raise ValueError("installed native extension does not match candidate wheel")
    print("Installed extension matches candidate wheel:", installed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("age", "audit", "wheel"))
    parser.add_argument("path", type=Path, nargs="?")
    args = parser.parse_args()
    if args.operation == "age":
        age()
    elif args.operation == "audit":
        audit(args.path)
    else:
        wheel_check(args.path)
