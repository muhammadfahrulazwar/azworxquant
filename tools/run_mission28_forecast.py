"""Compare verified local Kronos and TimesFM artifacts on matched synthetic development origins."""

import argparse
from contextlib import closing
from hashlib import file_digest
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from time import perf_counter

from azworxquant.v6.forecast_data import MINUTE, validate_values
from azworxquant.v6.forecast_lab import Candidate, digest, run_benchmark
from azworxquant.v6.ledger import encode
from azworxquant.v6.terminal_jobs import controlled_root
from tools.run_mission16_forecast import block_network

KRONOS_SOURCE = "67b630e67f6a18c9e9be918d9b4337c960db1e9a"
TIMESFM_SOURCE = "918df02c9d366b2145bc5876135fa2131d3ed2a6"
KRONOS_WEIGHTS = "a7d5f37e2e9fbd9891f7d7d4f72574512dd1f704fee14223e0a8cd0fbf54197c"
TOKENIZER_WEIGHTS = "59d85f6af76a2c3b8240ea06cb21db4213b4eeca053f246b23e29cf832fc6bee"
TIMESFM_WEIGHTS = "2f776efe6245e42b24bc4153ffdf61810140210e4bd3b01fb21f7aa779ab6ce8"
KRONOS_CONFIG = "70daca2cb11e3a979dd6b8ac12ee08e2aace877acf28f5b8dfb4fe5609736201"
TOKENIZER_CONFIG = "2366e7ccfec76cbc19cf3c4c1b9c5d901be336ca1e83f2d2292c9bff381b77a2"


def verified_checkout(root, revision):
    root = root.resolve(strict=True)
    git = ["git", "-c", f"safe.directory={root}", "-c", "core.autocrlf=true", "-C", str(root)]
    head = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
    status = subprocess.check_output([*git, "status", "--porcelain"], text=True)
    if head != revision or status:
        raise ValueError("expected an unmodified pinned upstream checkout")
    return root


def verified_file(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"artifact hash mismatch: {path.name}")
    return path


def kronos_candidate(model, tokenizer):
    import pandas as pd
    import torch
    from model.kronos import Kronos, KronosPredictor, KronosTokenizer
    from safetensors.torch import load_file

    start = perf_counter()
    network = Kronos(**json.loads(verified_file(model / "config.json", KRONOS_CONFIG).read_bytes()))
    encoder = KronosTokenizer(**json.loads(verified_file(tokenizer / "config.json", TOKENIZER_CONFIG).read_bytes()))
    network.load_state_dict(load_file(verified_file(model / "model.safetensors", KRONOS_WEIGHTS), device="cpu"))
    encoder.load_state_dict(load_file(verified_file(tokenizer / "model.safetensors", TOKENIZER_WEIGHTS), device="cpu"))
    predictor = KronosPredictor(network.eval(), encoder.eval(), device="cpu", max_context=32)

    def predict(request):
        closes = [row.close for row in request.window]
        opens = [closes[0], *closes[:-1]]
        # Synthetic endpoint-derived OHLC. Kronos supplies zero placeholders for unavailable volume.
        proxy = pd.DataFrame({"open": opens, "close": closes,
                              "high": list(map(max, zip(opens, closes))),
                              "low": list(map(min, zip(opens, closes)))})
        past = pd.Series(pd.to_datetime([row.start for row in request.window], utc=True))
        future = pd.Series(pd.to_datetime([request.origin + step * MINUTE for step in range(request.horizon)], utc=True))
        with torch.inference_mode():
            frame = predictor.predict(proxy, past, future, request.horizon,
                                      top_k=1, top_p=1.0, verbose=False)
        return validate_values(request, frame["close"].astype(float).tolist()), {}

    return Candidate("local", "kronos-mini-close-proxy", "local", predict, KRONOS_SOURCE,
                     cold_start_ms=(perf_counter() - start) * 1000,
                     binding=digest([KRONOS_WEIGHTS, TOKENIZER_WEIGHTS, KRONOS_CONFIG, TOKENIZER_CONFIG,
                                     "causal-endpoint-ohlc-greedy-v1"]))


def timesfm_candidate(artifact):
    import numpy as np
    import torch
    from timesfm import ForecastConfig, TimesFM_2p5_200M_torch

    start = perf_counter()
    predictor = TimesFM_2p5_200M_torch(torch_compile=False)
    predictor.load_checkpoint(str(verified_file(artifact / "model.safetensors", TIMESFM_WEIGHTS)))
    predictor.compile(ForecastConfig(max_context=32, max_horizon=16, normalize_inputs=True))

    def predict(request):
        with torch.inference_mode():
            values, _ = predictor.forecast(
                horizon=request.horizon, inputs=[np.array([row.close for row in request.window])],
            )
        return validate_values(request, values[0].astype(float).tolist()), {}

    return Candidate("local", "timesfm-2.5-200m", "local", predict, TIMESFM_SOURCE,
                     cold_start_ms=(perf_counter() - start) * 1000,
                     binding=digest([TIMESFM_WEIGHTS, "normalized-cpu-v1"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("workspace", "kronos-source", "kronos-model", "kronos-tokenizer", "timesfm-source", "timesfm-model"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    if not sys.platform.startswith("linux"):
        parser.error("use the isolated Linux CPU forecasting environment")
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    os.environ["HF_HUB_OFFLINE"] = "1"
    root = controlled_root(args.workspace)
    root.mkdir(mode=0o700, parents=True)
    sources = (verified_checkout(args.kronos_source, KRONOS_SOURCE),
               verified_checkout(args.timesfm_source, TIMESFM_SOURCE))
    sys.path[:0] = [str(sources[0]), str(sources[1] / "src")]
    sys.addaudithook(block_network)
    import torch

    torch.set_num_threads(1)
    torch.manual_seed(0)
    candidates = (kronos_candidate(args.kronos_model, args.kronos_tokenizer),
                  timesfm_candidate(args.timesfm_model))
    with closing(sqlite3.connect(root / "forecast.sqlite")) as db:
        results = {str(h): run_benchmark(db, candidates, horizon=h, matched_horizon=4) for h in (1, 2, 4)}
    (root / "upstream-forecasts.json").write_text(encode(results) + "\n", encoding="utf-8")
    if any(not result["matched_origins"] or any(model["failures"] for model in result["models"])
           for result in results.values()):
        parser.exit(1, "One or more candidate forecasts failed. Inspect the sealed results.\n")
    print(encode({h: result["id"] for h, result in results.items()}))


if __name__ == "__main__":
    main()
