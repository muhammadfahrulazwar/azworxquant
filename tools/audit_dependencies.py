"""Dependency inventory and direct OSV scanner v1; no extra runtime package."""
import datetime
import hashlib
import importlib.metadata as md
import json
from pathlib import Path
import re
import sys
from urllib.request import Request,urlopen

PACKAGES={"duckdb":("1.4.4","MIT"),"websockets":("16.0","BSD-3-Clause")}
ROOT=Path(__file__).resolve().parents[1]
OSV="https://api.osv.dev/v1/query"


def get_json(url,data=None):
    req=Request(url,data=None if data is None else json.dumps(data).encode(),
                headers={"Content-Type":"application/json","User-Agent":"AzworxQuant-dependency-audit/1"})
    with urlopen(req,timeout=30) as res:
        return json.load(res)


def main():
    wheel_dir=Path(sys.argv[1])
    pins=(ROOT/"requirements-phase02-candidate.txt").read_text()
    components=[]
    findings=[]
    for name,(ver,license_id) in PACKAGES.items():
        if md.version(name)!=ver:
            raise RuntimeError("Installed version mismatch")
        files=list(wheel_dir.glob(name+"-"+ver+"-*.whl"))
        if len(files)!=1:
            raise RuntimeError("Expected one downloaded wheel")
        path=files[0]
        h=hashlib.sha256(path.read_bytes()).hexdigest()
        if "--hash=sha256:"+h not in pins:
            raise RuntimeError("Wheel hash not pinned")
        pypi=get_json("https://pypi.org/pypi/"+name+"/"+ver+"/json")
        matches=[x for x in pypi["urls"] if x["filename"]==path.name and x["digests"]["sha256"]==h]
        if len(matches)!=1:
            raise RuntimeError("PyPI digest mismatch")
        metadata=md.metadata(name)
        info={"name":name,"version":ver,"wheel":path.name,"sha256":h,
              "license_expected":license_id,"license":metadata.get("License"),
              "license_expression":metadata.get("License-Expression"),
              "license_classifiers":[x for x in metadata.get_all("Classifier",[]) if x.startswith("License ::")],
              "pypi_digest_match":True,"pypi_url":matches[0]["url"]}
        print("PACKAGE "+json.dumps(info,sort_keys=True),flush=True)
        components.append({"type":"library","name":name,"version":ver,
            "purl":"pkg:pypi/"+name+"@"+ver,"hashes":[{"alg":"SHA-256","content":h}],
            "licenses":[{"license":{"id":license_id}}]})
        reply=get_json(OSV,{"package":{"name":name,"ecosystem":"PyPI"},"version":ver})
        if not isinstance(reply,dict) or ("vulns" in reply and not isinstance(reply["vulns"],list)):
            raise RuntimeError("Unexpected OSV response")
        vulns=[{"id":v["id"],"aliases":v.get("aliases",[]),"summary":v.get("summary","")} for v in reply.get("vulns",[])]
        findings.extend(vulns)
        print("OSV "+json.dumps({"package":name,"version":ver,"findings":vulns},sort_keys=True),flush=True)
    sbom={"bomFormat":"CycloneDX","specVersion":"1.5","version":1,
          "metadata":{"timestamp":datetime.datetime.now(datetime.timezone.utc).isoformat(),
                      "tools":[{"vendor":"AzworxQuant","name":"direct-osv-audit","version":"1"}]},
          "components":components}
    Path("phase02-sbom.json").write_text(json.dumps(sbom,indent=2),encoding="utf-8")
    print("SBOM "+json.dumps(sbom,sort_keys=True),flush=True)
    print("AUDIT "+json.dumps({"scanner":"direct-osv-audit/1","database":OSV,
        "timestamp":datetime.datetime.now(datetime.timezone.utc).isoformat(),"finding_count":len(findings)}),flush=True)
    if findings:
        raise SystemExit(1)


if __name__=="__main__":
    main()
