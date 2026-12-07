"""Interactive 7-role AI Research Council session runner for V6.1 Mission 14."""

import argparse
import getpass
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from azworxquant.v6.ai_provider import AIProviderConfig, UniversalAIProvider
from azworxquant.v6.learning import run_async_research_council
from azworxquant.v6.runtime import build_fixture_ledger, run_research_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    key = getpass.getpass("Enter 9Router API key (hidden): ").strip()
    if not key:
        raise SystemExit("Aborted: empty API key")
    os.environ["AZWORX_AI_API_KEY"] = key
    try:
        root = args.output_dir.resolve()
        root.mkdir(parents=True, exist_ok=True)
        cfg = AIProviderConfig(
            provider_name="9router",
            api_base_url="http://localhost:20128/v1",
            default_model="oc/deepseek-v4.1-flash-free",
            allowed_models=["oc/deepseek-v4.1-flash-free"],
            free_models=["oc/deepseek-v4.1-flash-free"],
            max_output_tokens=2048,
            max_total_tokens=32768,
            request_budget=7,
            timeout_seconds=60.0,
            max_retries=0,
            external_inference_enabled=True,
            paid_usage_permitted=False,
            use_json_response_format=True,
        )
        prov = UniversalAIProvider(cfg)
        ledger = root / "ledger.sqlite"
        seeded = build_fixture_ledger(ledger)
        runs = seeded["runs"]
        cycles = [
            {
                "champion_id": runs["S0:window-a:holdout"],
                "challenger_id": runs["S1:window-a:holdout"],
                "observation_id": runs["S1:window-a:dev"],
            }
        ]
        summary = run_research_pipeline(
            ledger_path=ledger,
            registry_path=root / "registry.sqlite",
            memory_path=root / "memory.sqlite",
            vault_dir=root / "vault",
            cycles=cycles,
            summary_out=root / "research_summary.md",
            provider=prov,
        )
        print(json.dumps(summary, indent=2))
    finally:
        os.environ.pop("AZWORX_AI_API_KEY", None)
        key = ""


if __name__ == "__main__":
    main()
