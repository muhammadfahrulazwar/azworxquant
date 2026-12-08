"""Controlled exact overage, broker-owned reconciliation and Terminal workflow."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from importlib.util import find_spec
import json
import os
from pathlib import Path
import socket
import sqlite3
from tempfile import TemporaryDirectory
import threading
import unittest

from azworxquant.v6 import forecast_lab, orchestrator, research_evidence
from azworxquant.v6.ai_gateway import AttemptError
from azworxquant.v6.prediction import verified_predictions
from azworxquant.v6.terminal_broker import TerminalBroker, accounting_history
from test_v6_mission18 import Client, poll
from test_v6_mission22b import _fake_external_transport, _write_gateway_config

SPEC = {"mode": "configured-external", "external_authorized": True, "request_budget": 7,
        "provider_request_budget": 7, "token_budget": 16384, "cost_budget": 0}


def profile(root, headroom, port=None):
    path = _write_gateway_config(root / "provider.json")
    cfg = json.loads(path.read_bytes())
    p = cfg["providers"][0]
    p.update(reservation_headroom_tokens=headroom, max_output_tokens=512)
    if port:
        p["api_base_url"] = f"http://127.0.0.1:{port}/v1"
    cfg["limits"]["tokens"] = p["limits"]["tokens"] = 16384
    p["model_aliases"] = {"test-model": "authorized-upstream"}
    path.write_text(json.dumps(cfg))
    return path


def response(_profile, _path, _secret, body):
    base = json.loads(_fake_external_transport(returned_model="authorized-upstream")(
        _profile, _path, _secret, body))
    base["usage"] = {"prompt_tokens": 1094, "completion_tokens": 386, "total_tokens": 1480,
                     "completion_tokens_details": {"reasoning_tokens": 200}}
    base["reported_cost_nano_usd"] = 0
    return json.dumps(base).encode()


def exact_body(letter="x"):
    payload = {"model": "test-model", "max_tokens": 512, "messages": [
        {"role": "system", "content": "Research only. Role: MacroAnalyst."},
        {"role": "user", "content": "{}"}]}
    raw = json.dumps(payload, separators=(",", ":")).encode()
    payload["messages"][0]["content"] += letter * (556 - len(raw))
    return json.dumps(payload, separators=(",", ":")).encode()


def save_evidence(name, body):
    if folder := os.getenv("AQ_M27_EVIDENCE"):
        root = Path(folder)
        root.mkdir(parents=True, exist_ok=True)
        (root / f"{name}.json").write_text(json.dumps(body, indent=2) + "\n")


class BrokerTests(unittest.TestCase):
    def test_exact_mission22b_overage_then_authorized_headroom(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            body = exact_body()
            self.assertEqual(len(body) + 64 + 512, 1132)
            artifact = {}
            for headroom in (0, 512):
                broker = TerminalBroker(profile(root, headroom), {"mock-a": "fixture-secret"}, transport=response)
                job = f"job-{headroom}"
                if headroom:
                    raw = broker("mock-a", "/chat/completions", body, session_cfg=SPEC, work=root / job, cycle=1)
                    self.assertEqual(json.loads(raw)["usage"]["total_tokens"], 1480)
                else:
                    with self.assertRaisesRegex(AttemptError, "provider_usage_overage"):
                        broker("mock-a", "/chat/completions", body, session_cfg=SPEC, work=root / job, cycle=1)
                row, = accounting_history(root / "jobs.sqlite", job)
                self.assertEqual(row["reserved_tokens"], 1132 + headroom)
                self.assertEqual(row["reported_tokens"], 1480)
                self.assertEqual(row["reasoning_tokens"], 200)
                self.assertEqual(row["reported_cost_nano_usd"], 0)
                self.assertEqual(row["charged_tokens"], 1480)
                artifact[str(headroom)] = row
            save_evidence("exact-overage", artifact)

    def test_effective_charge_releases_headroom_and_enforces_hard_cap(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            cfg = profile(root, 512)
            broker = TerminalBroker(cfg, {"mock-a": "fixture-secret"}, transport=response)
            spec = {**SPEC, "token_budget": 3200}
            for letter in "xy":
                broker("mock-a", "/chat/completions", exact_body(letter), session_cfg=spec, work=root / "job", cycle=1)
            with self.assertRaisesRegex(AttemptError, "token_budget_exhausted"):
                broker("mock-a", "/chat/completions", exact_body("z"), session_cfg=spec, work=root / "job", cycle=1)
            rows = accounting_history(root / "jobs.sqlite", "job")
            self.assertEqual(len(rows), 2)
            self.assertEqual(sum(row["charged_tokens"] for row in rows), 2960)

    def test_missing_usage_is_not_zero_and_invalid_reasoning_latches(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            path = profile(root, 512)

            def missing(*args):
                body = json.loads(response(*args))
                body.pop("usage")
                body.pop("reported_cost_nano_usd")
                return json.dumps(body).encode()

            def invalid(*args):
                body = json.loads(response(*args))
                body["usage"]["completion_tokens_details"]["reasoning_tokens"] = 387
                return json.dumps(body).encode()

            broker = TerminalBroker(path, {"mock-a": "fixture-secret"}, transport=missing)
            broker("mock-a", "/chat/completions", exact_body(), session_cfg=SPEC, work=root / "missing", cycle=1)
            row, = accounting_history(root / "jobs.sqlite", "missing")
            self.assertEqual(row["usage_state"], "unavailable")
            self.assertIsNone(row["reported_tokens"])
            self.assertEqual(row["charged_tokens"], 1644)
            broker = TerminalBroker(path, {"mock-a": "fixture-secret"}, transport=invalid)
            with self.assertRaisesRegex(AttemptError, "invalid_usage"):
                broker("mock-a", "/chat/completions", exact_body(), session_cfg=SPEC, work=root / "invalid", cycle=1)
            with self.assertRaisesRegex(AttemptError, "provider_usage_overage"):
                broker("mock-a", "/chat/completions", exact_body("y"), session_cfg=SPEC, work=root / "invalid", cycle=1)

    def test_concurrent_timeout_reservation_survives_new_broker(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            path = profile(root, 512)
            spec = {**SPEC, "token_budget": 3000}
            entered, release = threading.Event(), threading.Event()

            def timed_out(*_args):
                entered.set()
                if not release.wait(timeout=5):
                    raise AssertionError("timed-out request was not released")
                raise AttemptError("timeout")

            broker = TerminalBroker(path, {"mock-a": "fixture-secret"}, transport=timed_out)

            def call(subject, letter):
                return subject("mock-a", "/chat/completions", exact_body(letter),
                               session_cfg=spec, work=root / "job", cycle=1)

            with ThreadPoolExecutor(max_workers=1) as pool:
                pending = pool.submit(call, broker, "x")
                try:
                    self.assertTrue(entered.wait(timeout=5))
                    with self.assertRaisesRegex(AttemptError, "token_budget_exhausted"):
                        call(broker, "y")
                finally:
                    release.set()
                with self.assertRaisesRegex(AttemptError, "^timeout$"):
                    pending.result()
            restarted = TerminalBroker(path, {"mock-a": "fixture-secret"}, transport=response)
            with self.assertRaisesRegex(AttemptError, "broker_duplicate_request"):
                call(restarted, "x")
            with self.assertRaisesRegex(AttemptError, "token_budget_exhausted"):
                call(restarted, "y")
            row, = accounting_history(root / "jobs.sqlite", "job")
            self.assertEqual(row["charged_tokens"], 1644)
            self.assertEqual(row["usage_state"], "pending")


@contextmanager
def terminal(root, bundle, license_path):
    import uvicorn
    from azworxquant.v6.terminal import create_app

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    token = "mission27-bounded-mock-council"
    os.environ["AQ_M27_TEST_SECRET"] = "synthetic-mission27-credential"
    path = profile(root, 1024)
    cfg = json.loads(path.read_bytes())
    cfg["providers"][0]["api_key_env_var"] = "AQ_M27_TEST_SECRET"
    path.write_text(json.dumps(cfg))
    app = create_app(root / "jobs", port=port, bootstrap_token=token, provider_config=path,
                     bundle=Path(bundle), license_path=Path(license_path), external_authorized=True, external_transport=response)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        poll(lambda: server.started, bool)
        yield f"http://127.0.0.1:{port}", token
    finally:
        server.should_exit = True
        thread.join(timeout=8)
        os.environ.pop("AQ_M27_TEST_SECRET", None)


class ForecastTests(unittest.TestCase):
    def test_matched_development_origins_across_horizons_and_regimes(self):
        with sqlite3.connect(":memory:") as db:
            reports = forecast_lab.run_matched_horizons(db)
            populations = []
            for report in reports.values():
                self.assertEqual(report["partition"], "development")
                keys = {(forecast["scenario"], forecast["origin_utc"])
                        for forecast, _, outcome in verified_predictions(db, report["id"])
                        if outcome and outcome["status"] == "resolved"}
                self.assertEqual(set(forecast_lab.SCENARIOS), {scenario for scenario, _ in keys})
                self.assertEqual(report["matched_origins"], len(keys))
                populations.append(keys)
            self.assertTrue(all(keys == populations[0] for keys in populations))
            save_evidence("matched-horizons", reports)


class BrowserTests(unittest.TestCase):
    def test_complete_supervisor_backed_mock_cycle(self):
        bundle, license_path = os.getenv("AQ_LIGHTWEIGHT_BUNDLE"), os.getenv("AQ_LIGHTWEIGHT_LICENSE")
        if not (bundle and license_path and find_spec("playwright") and find_spec("fastapi")):
            if os.getenv("AQ_REQUIRE_BROWSER") == "1":
                self.fail("mandatory browser dependencies unavailable")
            self.skipTest("browser or Terminal dependencies unavailable")
        from playwright.sync_api import expect, sync_playwright

        options = {"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.getenv("AQ_PLAYWRIGHT_CHANNEL") else {}
        with TemporaryDirectory() as temp, terminal(Path(temp), bundle, license_path) as (origin, token), \
                sync_playwright() as playwright, playwright.chromium.launch(**options) as browser:
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            client = Client(origin)
            client.login(token)
            self.assertEqual(Client(origin).call("/orchestrator", {})[0], 401)
            # Login tokens rotate on first use; use the authenticated cookie for this browser context.
            cookie, = [cookie for handler in client.opener.handlers if hasattr(handler, "cookiejar")
                       for cookie in handler.cookiejar]
            page.context.add_cookies([{"name": cookie.name, "value": cookie.value, "url": origin}])
            page.goto(origin)
            page.get_by_role("link", name="Research Orchestrator").click()
            page.get_by_label("Evidence dataset").select_option(research_evidence.DATASET)
            page.get_by_label("Council mode").select_option("configured-external")
            page.get_by_label("Maximum cycles").fill("1")
            page.get_by_label("Request budget").fill("7")
            page.get_by_role("button", name="Start synthetic session").click()
            expect(page.get_by_text("maximum_cycle_count", exact=True)).to_be_visible(timeout=30000)
            expect(page.get_by_role("heading", name="Gateway accounting")).to_be_visible()
            page.get_by_text("Advanced request diagnostics", exact=True).click()
            expect(page.get_by_text("authorized-upstream", exact=True).first).to_be_visible()
            jobs = client.call("/jobs")[1]
            job = next(row for row in jobs if row["spec"]["kind"] == "orchestrator")
            data = poll(lambda: client.call("/orchestrator/" + job["id"])[1],
                        lambda state: state["job"]["state"] == "completed")
            phases = {row["stage"]: row for row in data["trace"]}
            self.assertEqual(phases["terminal"]["output"]["completed_cycles"], 1)
            self.assertEqual(phases["council"]["output"]["mode"], "external-mock")
            self.assertEqual(phases["council"]["output"]["usage"]["reported_tokens"], 10360)
            self.assertEqual(phases["council"]["output"]["usage"]["charged_tokens"], 10360)
            self.assertEqual(len(data["broker_accounting"]), len(orchestrator.ROLES))
            self.assertTrue(all(row["usage_state"] == "reconciled" for row in data["broker_accounting"]))
            self.assertTrue(all(row["estimated_tokens"] < row["reported_tokens"] <= row["reserved_tokens"]
                                for row in data["broker_accounting"]))
            self.assertEqual(phases["validation"]["status"], "completed")
            self.assertEqual(phases["experiment"]["status"], "completed")
            self.assertEqual(phases["reflection"]["status"], "completed")
            save_evidence("complete-cycle", data)
            for label, width, height in (("desktop", 1440, 1000), ("mobile", 390, 844)):
                page.set_viewport_size({"width": width, "height": height})
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                if output := os.getenv("AQ_M27_SCREENSHOTS"):
                    folder = Path(output)
                    folder.mkdir(parents=True, exist_ok=True)
                    page.screenshot(path=folder / f"gateway-{label}.png", full_page=True)
            prior = page.get_by_label("Reuse verified source session")
            expect(prior.locator(f'option[value="{job["id"]}"]')).to_have_count(1)
            prior.select_option(job["id"])
            page.get_by_label("Council mode").select_option("deterministic")
            page.get_by_role("button", name="Start synthetic session").click()
            expect(page.get_by_role("heading", name="Reused development memory")).to_be_visible(timeout=30000)
            expect(page.get_by_text("maximum_cycle_count", exact=True)).to_be_visible(timeout=30000)
            reuse_job = next(row for row in client.call("/jobs")[1] if row["id"] != job["id"])
            reuse = client.call("/orchestrator/" + reuse_job["id"])[1]
            council = next(row["output"] for row in reuse["trace"] if row["stage"] == "council")
            self.assertEqual(council["reused_memory"][0]["source_session"], job["id"])
            save_evidence("memory-reuse", reuse)
