"""One-shot interactive authenticated 9Router synthetic smoke test for Mission 13."""

import getpass
import hashlib
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from azworxquant.v6.ai_provider import AIProviderConfig, UniversalAIProvider


def main() -> None:
    key = getpass.getpass("Enter 9Router API key (hidden): ").strip()
    if not key:
        raise SystemExit("Aborted: empty API key")
    os.environ["AZWORX_AI_API_KEY"] = key
    try:
        raw = Path("fixtures/synthetic_xauusd_mission01.csv").read_bytes()
        cfg = AIProviderConfig(
            provider_name="9router",
            api_base_url="http://localhost:20128/v1",
            default_model="oc/deepseek-v4.1-flash-free",
            allowed_models=["oc/deepseek-v4.1-flash-free"],
            free_models=["oc/deepseek-v4.1-flash-free"],
            max_output_tokens=2048,
            max_total_tokens=4096,
            request_budget=1,
            timeout_seconds=60.0,
            max_retries=0,
            external_inference_enabled=True,
            paid_usage_permitted=False,
            use_json_response_format=True,
        )
        prov = UniversalAIProvider(cfg)
        ctx = {
            "strategy": "S1",
            "dataset": hashlib.sha256(raw).hexdigest(),
            "synthetic_authorized": True,
            "provenance_source": "approved-synthetic-fixture",
            "record": {"observe": {"structures": 24, "prediction": {"forecasts": 0}}},
            "prior_episodes": [],
        }
        opinion = prov.synthesize("MacroAnalyst", ctx)
        print(
            json.dumps(
                {
                    "test_classification": "connectivity-and-structured-output-smoke-test (not quantitative research)",
                    "opinion": opinion,
                    "usage": prov.usage_report(),
                },
                indent=2,
            )
        )
    finally:
        os.environ.pop("AZWORX_AI_API_KEY", None)
        key = ""


if __name__ == "__main__":
    main()
