"""Tests for V6.1 Mission 14 — Integrated 7-Role Async AI Council & Dashboard Per-Role View."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from azworxquant.market_data.core import checksum
import azworxquant.v6.dashboard as dash
from azworxquant.v6.ai_provider import (
    APPROVED_SYNTHETIC_FIXTURE_HASHES,
    AIProviderConfig,
    UniversalAIProvider,
)
from azworxquant.v6.knowledge_graph import build_knowledge_graph, retrieve_evidence
from azworxquant.v6.learning import export_obsidian_vault, run_async_research_council
from azworxquant.v6.runtime import build_fixture_ledger
from tests.test_v6_mission08 import _sample_record


class _SevenRoleMockHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        sys_msg = body["messages"][0]["content"]
        role = sys_msg.split("You are ", 1)[1].split(" in ", 1)[0]
        content = json.dumps({
            "summary": f"{role} concise analysis on approved synthetic fixture.",
            "limits_mutable": False,
        })
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({
            "model": "deepseek-v4.1-flash-free",
            "choices": [{"finish_reason": "stop", "message": {"content": content}}],
            "usage": {"prompt_tokens": 200, "completion_tokens": 40, "total_tokens": 240},
        }).encode())


class TestMission14(unittest.TestCase):
    def test_async_seven_role_council_telemetry_and_memory_integration(self) -> None:
        approved_sha = next(iter(APPROVED_SYNTHETIC_FIXTURE_HASHES))
        exp1, rec1 = _sample_record(strategy="S1", status="unvalidated", dataset=approved_sha)
        exp2, rec2 = _sample_record(strategy="S1", status="unvalidated", dataset=approved_sha, net_pnl="2.50")

        srv = ThreadingHTTPServer(("127.0.0.1", 0), _SevenRoleMockHandler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                mem = root / "memory.sqlite"
                vault = root / "vault"
                cfg = AIProviderConfig(
                    provider_name="9router",
                    api_base_url=f"http://127.0.0.1:{srv.server_port}/v1",
                    default_model="oc/deepseek-v4.1-flash-free",
                    allowed_models=["oc/deepseek-v4.1-flash-free"],
                    free_models=["oc/deepseek-v4.1-flash-free"],
                    max_output_tokens=2048,
                    max_total_tokens=32768,
                    request_budget=7,
                    max_retries=0,
                    external_inference_enabled=True,
                    paid_usage_permitted=False,
                    use_json_response_format=True,
                )
                prov = UniversalAIProvider(cfg)
                res1 = run_async_research_council(
                    mem,
                    exp1,
                    rec1,
                    provider=prov,
                    synthetic_authorized=True,
                    provenance_source="approved-synthetic-fixture",
                    max_workers=2,
                )
                self.assertEqual(res1["roles_executed"], 7)
                self.assertEqual(res1["execution_mode"], "external-ai")
                self.assertEqual(prov.usage_report()["requests_used"], 7)
                self.assertEqual(len(res1["telemetry"]["per_role_latency_ms"]), 7)
                self.assertGreaterEqual(res1["telemetry"]["total_duration_ms"], 0.0)
                self.assertGreater(res1["telemetry"]["tracemalloc_peak_kb"], 0.0)

                # Cycle 2 retrieves Cycle 1 deterministically without extra API budget
                res2 = run_async_research_council(mem, exp2, rec2, max_workers=2)
                self.assertEqual(res2["execution_mode"], "deterministic-fallback")
                self.assertIn(res1["episode"]["episode_id"], res2["prior_episode_ids"])

                graph = build_knowledge_graph(mem)
                self.assertEqual(len(retrieve_evidence(graph, strategy="S1")), 2)
                exported = export_obsidian_vault(mem, vault)
                self.assertEqual(exported["episodes_exported"], 2)
                self.assertEqual(exported["decisions_exported"], 2)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_dashboard_renders_per_role_ai_opinions_and_launcher_script_exists(self) -> None:
        self.assertTrue(Path("tools/run_mission14_council.py").exists())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = root / "ledger.sqlite"
            mem = root / "memory.sqlite"
            seeded = build_fixture_ledger(ledger)
            exp1, rec1 = _sample_record(strategy="S1", status="unvalidated", dataset=seeded["dataset_sha256"])
            run_async_research_council(mem, exp1, rec1)

            bundle = b"window.LightweightCharts={createChart:()=>({addSeries:()=>({setData:()=>{}}),timeScale:()=>({fitContent:()=>{}})}),createSeriesMarkers:()=>({setMarkers:()=>{}}),CandlestickSeries:'c',LineSeries:'l'};"
            lic = b"Apache-2.0"
            with patch.multiple(dash, BUNDLE_SHA256=checksum(bundle), LICENSE_SHA256=checksum(lic)):
                html_text = dash.render(
                    ledger,
                    seeded["runs"]["S0:window-a:holdout"],
                    bundle,
                    lic,
                    memory=mem,
                ).decode("utf-8")

            self.assertIn("learning-council-roles", html_text)
            require_browser = os.environ.get("AQ_REQUIRE_BROWSER") == "1"
            try:
                sync_playwright = importlib.import_module("playwright.sync_api").sync_playwright
            except ImportError:
                if require_browser:
                    raise
                self.skipTest("playwright not installed")

            with sync_playwright() as p:
                browser = None
                for kwargs in ({"channel": "msedge"}, {"channel": "chrome"}, {}):
                    try:
                        browser = p.chromium.launch(**kwargs)
                        break
                    except Exception:
                        continue
                if browser is None:
                    if require_browser:
                        raise RuntimeError("No Playwright browser executable available")
                    self.skipTest("No Playwright browser executable available")
                page = browser.new_page()
                page.set_content(html_text)
                self.assertEqual(page.locator("#learning-council-roles tr").count(), 7)
                browser.close()


if __name__ == "__main__":
    unittest.main()
