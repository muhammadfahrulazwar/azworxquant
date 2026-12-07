"""Explicit one-year research acquisition, local storage only; emits metadata not prices."""
import argparse
from pathlib import Path
import json
from datetime import datetime, timezone
from hashlib import sha256
import os
import time

from .core import RawStore, reconcile, replay_hash, DataError
from .providers import BinanceVisionProvider, require_research, month_bounds
from .dataset import DatasetStore
from ..contracts import digest


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--year",type=int,required=True)
    p.add_argument("--root",type=Path,required=True)
    args=p.parse_args()
    require_research()
    if not 2018<=args.year<datetime.now(timezone.utc).year:
        raise DataError("Choose one completed calendar year")
    raw=RawStore(args.root)
    provider=BinanceVisionProvider(raw)
    start,_=month_bounds(f"{args.year}-01")
    _,end=month_bounds(f"{args.year}-12")
    keys=[]
    for month in range(1,13):
        key=provider.collect_month(f"{args.year}-{month:02}")
        keys.append(key)
        receipt=raw.read(key)
        print(json.dumps({"archive":receipt.request["url"],"raw_id":key,
            "checksum":receipt.request["checksum"].split()[0]}),flush=True)
        time.sleep(1)
    rows=reconcile(raw,keys,start,end)
    if any(row.bar.source!="binance_vision" for row in rows):
        raise DataError("Unexpected source")
    root=Path(__file__).resolve().parents[2]
    files=sorted((root/"azworxquant").rglob("*.py"))
    code=sha256(b"".join(p.relative_to(root).as_posix().encode()+b"\0"+p.read_bytes() for p in files)).hexdigest()
    config=sha256((root/"configs/paper.toml").read_bytes()).hexdigest()
    datasets=DatasetStore(raw)
    key=datasets.build(keys,start,end,code_sha=code,config_sha=config)
    manifest,loaded=DatasetStore(RawStore(args.root)).verify(key)
    assert len(loaded)==len(rows)
    assert replay_hash(reconcile(RawStore(args.root),keys,start,end))==manifest["replay_hash"]
    print(json.dumps({"source":manifest["source"],"synthetic":manifest["synthetic"],
        "symbol":manifest["symbol"],"start":manifest["start"],"end":manifest["end"],
        "count":manifest["count"],"manifest_id":key,"replay_hash":manifest["replay_hash"],
        "economic_hash":digest([x.bar.event_id for x in rows]),"partitions":len(manifest["partitions"]),
        "raw_ids":keys,"code_sha256":code,"config_sha256":config},sort_keys=True),flush=True)


if __name__=="__main__":
    main()
