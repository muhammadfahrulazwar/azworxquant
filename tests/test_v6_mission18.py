"""FastAPI integration, local security and real-browser terminal coverage."""

from contextlib import contextmanager, closing
import http.client
from http.cookiejar import CookieJar
from importlib.util import find_spec
import json
import os
from pathlib import Path
import re
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
from time import monotonic, sleep
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request

if __package__:
    from .terminal_launch_support import wait_for_launch
else:
    from terminal_launch_support import wait_for_launch

from azworxquant.v6.admission import require_research_source
from azworxquant.v6.runtime import DEFAULT_FIXTURE
from azworxquant.v6.terminal_jobs import WALL_LIMIT, Jobs, controlled_root, open_readonly, safe_file
from azworxquant.v6.terminal_evidence import dataset

REPO = Path(__file__).resolve().parents[1]
DEFAULT_JOB = {"kind": "backtest", "dataset": "xauusd-fixture",
               "strategy": "S1", "engine": "stdlib-reference"}
SECRET = "terminal-test-secret-example-provider"


def require_terminal():
    if find_spec("fastapi") is None or find_spec("uvicorn") is None:
        if os.environ.get("AQ_REQUIRE_TERMINAL") == "1":
            raise AssertionError("pinned terminal dependencies required")
        raise unittest.SkipTest("optional terminal dependencies unavailable")


def poll(get, predicate, timeout=15):
    start = monotonic()
    while monotonic() - start < timeout:
        value = get()
        if predicate(value):
            return value
        sleep(.06)
    raise AssertionError("terminal condition timed out")


@contextmanager
def live(root, extra=()):
    require_terminal()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    log = root / "server.log"
    config = root / "providers.json"
    config.write_bytes((REPO / "configs/ai_gateway.example.json").read_bytes())
    env = dict(os.environ, AZWORX_CUSTOM_A_API_KEY=SECRET)
    with log.open("w", encoding="utf-8") as handle, subprocess.Popen([
        sys.executable, "-m", "azworxquant.v6.terminal", "--workspace", str(root / "jobs"),
        "--port", str(port), "--no-browser", "--provider-config", str(config), *map(str, extra),
    ], cwd=REPO, env=env, stdout=handle, stderr=subprocess.STDOUT) as process:
        try:
            token = wait_for_launch(process, log, port)
            yield f"http://127.0.0.1:{port}", token
        finally:
            process.terminate()
            try:
                process.wait(timeout=7)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=7)
            if os.name == "nt":
                # Windows may briefly retain the workspace lock handle after subprocess exit.
                lock = root / "jobs" / ".owner.lock"
                deadline = monotonic() + 3
                while True:
                    try:
                        lock.unlink(missing_ok=True)
                        break
                    except PermissionError as exc:
                        if exc.winerror not in (32, 33) or monotonic() >= deadline:
                            raise
                        sleep(.05)


def open_context(page, destination, section):
    link = page.locator("#context-navigation").get_by_title(section, exact=True)
    if not link.count():
        page.locator("#navigation").get_by_role("link", name=destination, exact=True).click()
    link.click()


class Client:
    def __init__(self, origin):
        self.origin = origin
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))

    def call(self, path, body=None, headers=None):
        data = body if body is None or isinstance(body, bytes) else json.dumps(body).encode()
        base = {} if data is None else {
            "Origin": self.origin, "X-AQ-Local": "1", "Content-Type": "application/json",
        }
        request = urllib.request.Request(self.origin + "/api/v1" + path, data=data,
                                         headers={**base, **(headers or {})})
        try:
            with self.opener.open(request, timeout=12) as response:
                return response.code, json.load(response)
        except urllib.error.HTTPError as exc:
            return exc.code, json.load(exc)

    def login(self, token):
        status, _ = self.call("/session", {"token": token})
        if status != 200:
            raise AssertionError("test terminal authentication failed")


class TerminalCoreTests(unittest.TestCase):
    def test_dataset_and_historical_gate(self):
        self.assertEqual(dataset()["visible_partition"], "development")
        self.assertGreater(dataset()["rows"], 0)
        self.assertTrue(DEFAULT_FIXTURE.is_file())
        with self.assertRaisesRegex(ValueError, "unresolved"):
            require_research_source("authorized-historical")

    def test_missing_optional_dependencies_fail_cleanly(self):
        result = subprocess.run([sys.executable, "-S", "-m", "azworxquant.v6.terminal", "--help"],
                                cwd=REPO, env={**os.environ, "PYTHONPATH": ""}, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("optional terminal environment", result.stderr)

    def test_readonly_ledger_and_symlink_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            with closing(sqlite3.connect(root / "simulation.sqlite")) as db, db:
                db.execute("CREATE TABLE test(n)")
            with open_readonly(root, "simulation.sqlite") as db:
                with self.assertRaises(sqlite3.OperationalError):
                    db.execute("INSERT INTO test VALUES (1)")
            try:
                (root / "symlink.sqlite").symlink_to(root / "simulation.sqlite")
            except OSError:
                self.skipTest("symlink creation unavailable")
            with self.assertRaisesRegex(ValueError, "configured root"):
                with open_readonly(root, "symlink.sqlite"):
                    pass

    def test_artifact_identifiers_are_local_regular_files(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp).resolve()
            root = base / "artifacts"
            root.mkdir()
            artifact = root / "result.json"
            artifact.write_bytes(b"{}")
            (base / "outside.json").write_bytes(b"{}")
            (root / "directory").mkdir()
            self.assertEqual(safe_file(root, artifact.name, limit=2), artifact)
            for name in ("../outside.json", r"..\outside.json", str(base / "outside.json"),
                         "directory", "missing", "result.json:alternate", "result.json.",
                         "NUL", "..", ""):
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, "configured root"):
                    safe_file(root, name)
            with self.assertRaisesRegex(ValueError, "configured root"):
                safe_file(root, artifact.name, limit=1)
            private = base / "PRIVATE_HISTDATA"
            private.mkdir()
            (private / artifact.name).write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "configured root"):
                safe_file(private, artifact.name)

    def test_artifact_root_rejects_directory_redirects(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp).resolve()
            outside = base / "outside"
            child = outside / "nested"
            child.mkdir(parents=True)
            (child / "result.json").write_bytes(b"{}")
            alias = base / "alias"
            if os.name == "nt":
                subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(alias), str(outside)],
                               check=True, capture_output=True)
            else:
                alias.symlink_to(outside, target_is_directory=True)
            try:
                with self.assertRaisesRegex(ValueError, "configured root"):
                    safe_file(alias / "nested", "result.json")
                with self.assertRaisesRegex(ValueError, "reparse points"):
                    controlled_root(alias / "new")
            finally:
                if os.name == "nt":
                    alias.rmdir()
                else:
                    alias.unlink()

    @unittest.skipUnless(os.name == "nt", "Windows path spelling requires Windows")
    def test_artifact_accepts_windows_case_and_temp_spelling(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            artifact = root / "result.json"
            artifact.write_bytes(b"{}")
            changed_drive_case = Path(root.drive.swapcase() + str(root)[len(root.drive):])
            self.assertNotEqual(str(changed_drive_case), str(root))
            self.assertEqual(safe_file(changed_drive_case, "RESULT.JSON"), artifact)
            self.assertEqual(safe_file(Path(temp), artifact.name), artifact)

    def test_queue_cancellation_deduplication_and_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            release = threading.Event()
            with patch.object(Jobs, "_run", side_effect=lambda _id: release.wait(4)):
                queue = Jobs(root)
                try:
                    first, reused = queue.submit(DEFAULT_JOB)
                    self.assertEqual(first["state"], "queued")
                    self.assertFalse(reused)
                    self.assertEqual(queue.submit(DEFAULT_JOB)[0]["id"], first["id"])
                    self.assertEqual(queue.cancel(first["id"])["state"], "cancelled")
                    second, _ = queue.submit(DEFAULT_JOB)
                    queue.db("UPDATE jobs SET state='running',stage='starting' WHERE id=?", (second["id"],))
                    self.assertTrue(queue.cancel(second["id"])["cancel_requested"])
                finally:
                    release.set()
                    queue.close()
            restarted = Jobs(root)
            try:
                self.assertEqual(restarted.get(second["id"])["error"], "interrupted_by_restart")
            finally:
                restarted.close()

    def test_worker_failure_sanitized_and_budgeted(self):
        with tempfile.TemporaryDirectory() as tmp, patch(
            "azworxquant.v6.terminal_jobs.subprocess.Popen", side_effect=OSError(SECRET)
        ):
            queue = Jobs(Path(tmp))
            try:
                job, _ = queue.submit(DEFAULT_JOB)
                done = poll(lambda: queue.get(job["id"]), lambda j: j["state"] == "failed")
                self.assertEqual(done["error"], "worker_failed")
                self.assertNotIn(SECRET, json.dumps(done))
            finally:
                queue.close()


class TerminalAPITests(unittest.TestCase):
    def test_auth_origin_host_contract_and_provider_redaction(self):
        with tempfile.TemporaryDirectory() as tmp, live(Path(tmp)) as (origin, token):
            client = Client(origin)
            self.assertEqual(client.call("/health")[0], 401)
            self.assertEqual(client.call("/session", {"token": token}, {"Origin": "https://unapproved.invalid"})[0], 403)
            client.login(token)
            self.assertEqual(client.call("/session", {"token": token})[0], 401)
            self.assertEqual(client.call("/health")[1]["worker_limit"], 1)
            self.assertEqual(client.call("/health", headers={"Origin": "http://unapproved.invalid"})[0], 403)
            self.assertEqual(client.call("/jobs", DEFAULT_JOB, {"X-AQ-Local": ""})[0], 403)
            self.assertEqual(client.call("/jobs", {**DEFAULT_JOB, "command": "unsupported"})[0], 422)
            self.assertEqual(client.call("/jobs", {**DEFAULT_JOB, "dataset": "historical"})[0], 422)
            self.assertEqual(client.call("/jobs", {**DEFAULT_JOB, "strategy": "S2", "engine": "nautilus"})[0], 409)
            self.assertEqual(client.call("/jobs/../../outside")[0], 404)
            self.assertEqual(client.call("/jobs/" + "z"*32)[0], 422)
            self.assertEqual(client.call("/evidence/simulations?job_id=..%2fprivate")[0], 422)
            self.assertEqual(client.call("/session", {"token": "x"*5000})[0], 400)
            connection = http.client.HTTPConnection("127.0.0.1", int(origin.rsplit(":", 1)[1]), timeout=5)
            try:
                connection.request("GET", "/api/v1/health", headers={"Host": "rebind.invalid"})
                self.assertEqual(connection.getresponse().status, 403)
            finally:
                connection.close()
            code, profiles = client.call("/providers/validate", {})
            self.assertEqual(code, 200)
            self.assertTrue(profiles["data"]["profiles"][0]["credential_configured"])
            self.assertNotIn(SECRET, json.dumps(profiles))
            self.assertFalse(client.call("/security")[1]["data"]["historical_execution"])
            self.assertIn("/api/v1/jobs", client.call("/openapi.json")[1]["paths"])

    def test_real_worker_and_integrity_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp, live(Path(tmp)) as (origin, token):
            client = Client(origin)
            client.login(token)
            self.assertEqual(client.call("/evidence/simulations")[1]["status"], "empty")
            code, result = client.call("/jobs", DEFAULT_JOB)
            self.assertEqual(code, 202)
            job_id = result["job"]["id"]
            self.assertTrue(client.call("/jobs", DEFAULT_JOB)[1]["reused"])
            end = poll(lambda: client.call("/jobs/" + job_id)[1],
                       lambda row: row["state"] not in ("queued", "running"))
            self.assertEqual(end["state"], "completed")
            self.assertEqual(client.call("/jobs/" + job_id + "/result")[0], 200)
            stages = [row["stage"] for row in client.call("/jobs/" + job_id + "/log")[1]]
            self.assertEqual(stages[0], "queued")
            self.assertIn("starting", stages)
            self.assertEqual(stages[-1], "completed")
            section = "/evidence/simulations?job_id=" + job_id
            rows = client.call(section)[1]["data"]
            self.assertEqual({row["partition"] for row in rows}, {"development"})
            self.assertEqual({row["strategy"] for row in rows}, {"S0", "S1", "S2"})
            file = Path(tmp) / "jobs" / job_id / "simulation.sqlite"
            with closing(sqlite3.connect(file)) as db, db:
                db.execute("UPDATE simulation_run SET evidence='{}'")
            self.assertEqual(client.call(section), (409, {"error": "artifact_integrity_failed"}))


class TerminalBrowserTests(unittest.TestCase):
    def test_real_terminal_navigation_jobs_and_charts(self):
        require_terminal()
        bundle, license_file = (os.environ.get(key) for key in ("AQ_LIGHTWEIGHT_BUNDLE", "AQ_LIGHTWEIGHT_LICENSE"))
        if not bundle or not license_file or find_spec("playwright") is None:
            if os.environ.get("AQ_REQUIRE_BROWSER") == "1":
                self.fail("Playwright and verified chart assets required")
            self.skipTest("Playwright and verified chart assets required")
        from playwright.sync_api import expect, sync_playwright

        # Wait through the worker's deadline plus time for the UI to poll its final state.
        result_timeout = (WALL_LIMIT + 5) * 1000
        with tempfile.TemporaryDirectory() as tmp, live(Path(tmp), ("--bundle", bundle, "--license", license_file)) as (
            origin, token
        ), sync_playwright() as p, p.chromium.launch(**({"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.environ.get("AQ_PLAYWRIGHT_CHANNEL") else {})) as browser:
            context = browser.new_context(viewport={"width": 1440, "height": 1000})
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.goto(origin + "/#" + token)
            expect(page.get_by_role("heading", name="Trading")).to_be_visible()
            open_context(page, "Intelligence", "Research Overview")
            expect(page.get_by_text("No jobs yet.", exact=False)).to_be_visible()
            self.assertNotIn(token, page.url)
            open_context(page, "Intelligence", "Research Workspace")
            expect(page.get_by_text("Holdout remains separate.", exact=False)).to_be_visible()
            engine = page.get_by_role("combobox", name="Engine", exact=True)
            strategy = page.get_by_role("combobox", name="Strategy", exact=True)
            engine.select_option("nautilus")
            strategy.select_option("S2")
            expect(engine.locator('option[value="nautilus"]')).to_be_disabled()
            expect(engine).to_have_value("stdlib-reference")
            strategy.select_option("S1")
            expect(engine.locator('option[value="nautilus"]')).to_be_enabled()
            page.get_by_role("button", name="Start synthetic job").click()
            page.get_by_role("button", name="Load verified result").click(timeout=result_timeout)
            expect(page.get_by_role("heading", name="Development strategy comparison")).to_be_visible()
            expect(page.locator(".chart canvas").first).to_be_visible()
            # Requirements 3.7, 14.3, 14.4: benchmark comparison of every verified simulation, labeled synthetic.
            comparison = page.locator("section.panel").filter(
                has=page.get_by_role("heading", name="Development strategy comparison"))
            expect(comparison.locator('.panel-header [data-provenance="SYNTHETIC"]')).to_have_text("SYNTHETIC")
            expect(comparison.get_by_text("Synthetic · not evidence of real-market performance",
                                          exact=True)).to_be_visible()
            benchmark = page.get_by_role("table", name="Benchmark comparison")
            for column in ("Strategy", "Net PnL (USD)", "Drawdown (USD)", "Closed trades"):
                expect(benchmark.get_by_role("columnheader", name=column, exact=True)).to_be_visible()
            simulations = benchmark.locator("tbody tr")
            self.assertGreater(simulations.count(), 0)
            expect(benchmark.locator('tbody [data-provenance="SYNTHETIC"]')).to_have_count(simulations.count())
            expect(comparison.locator(".stat-tile")).to_have_count(4)
            open_context(page, "Intelligence", "Forecasting Lab")
            page.get_by_role("button", name="Start synthetic job").click()
            page.get_by_role("button", name="Load verified result").click(timeout=result_timeout)
            forecast_benchmark = page.locator("section").filter(
                has=page.get_by_role("heading", name=re.compile(r"^Benchmark "))
            )
            moving_average = forecast_benchmark.get_by_role("cell", name="moving-average", exact=True)
            expect(moving_average).to_be_visible()
            open_context(page, "Intelligence", "AI Research Council")
            page.get_by_role("button", name="Start synthetic job").click()
            page.get_by_role("button", name="Load verified result").click(timeout=result_timeout)
            expect(page.get_by_text("PredictionAnalyst", exact=True)).to_be_visible()
            open_context(page, "Intelligence", "Experiment History")
            page.get_by_label("Search jobs").fill("forecast")
            expect(page.get_by_role("cell", name="forecast", exact=True)).to_be_visible()
            open_context(page, "Intelligence", "Data Engine Lab")
            expect(page.get_by_text("Data Engine Lab is unavailable", exact=False)).to_be_visible()
            open_context(page, "Settings", "Provider Settings")
            page.get_by_role("button", name="Validate saved configuration").click()
            expect(page.get_by_text("Configuration verified locally.")).to_be_visible()
            self.assertNotIn(SECRET, page.content())
            open_context(page, "Settings", "Security & Admission")
            expect(page.get_by_text("human-owner-approval")).to_be_visible()
            # The publication-age gate opens at NATIVE_GATE_UTC, so its expected state comes from
            # the real gate rule evaluated now. Approval and admission evidence stay CLOSED, and
            # historical execution stays blocked either way.
            from tools.mission14_pilot import native_gate
            expected = {"human-owner-approval": "CLOSED",
                        "native-rc10-publication-age": native_gate()["status"],
                        "native-rc10-admission-evidence": "CLOSED"}
            gate_panel = page.locator("section").filter(
                has=page.get_by_role("heading", name="Independent admission gates"))
            gate_rows = gate_panel.locator("tbody tr")
            expect(gate_rows).to_have_count(3)
            for gate, status in expected.items():
                row = gate_rows.filter(has=page.get_by_role("cell", name=gate, exact=True))
                expect(row).to_have_count(1)
                expect(row.get_by_text(status, exact=True)).to_be_visible()
            closed = sum(status == "CLOSED" for status in expected.values())
            expect(page.get_by_text("CLOSED", exact=True)).to_have_count(closed)
            expect(page.get_by_text("Historical execution is blocked.", exact=False)).to_be_visible()
            shot = os.environ.get("AQ_TERMINAL_SCREENSHOTS")
            if shot:
                root = Path(shot)
                root.mkdir(parents=True, exist_ok=True)
                open_context(page, "Intelligence", "Backtesting Terminal")
                expect(page.get_by_role("heading", name="Development strategy comparison")).to_be_visible()
                page.screenshot(path=root / "desktop.png", full_page=True)
                page.set_viewport_size({"width": 390, "height": 844})
                # At 760px or less the navigation is an overlay opened from the menu button.
                page.get_by_role("button", name="Open navigation").click()
                open_context(page, "Intelligence", "Forecasting Lab")
                expect(moving_average).to_be_visible()
                self.assertEqual(page.locator("body").evaluate("(body) => body.scrollWidth"), 390)
                page.screenshot(path=root / "mobile.png", full_page=True)
            self.assertEqual(errors, [])

        # Seed one genuine manager failure, then exercise the real API-backed failure view.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("azworxquant.v6.terminal_jobs.subprocess.Popen", side_effect=OSError("test worker unavailable")):
                manager = Jobs(root / "jobs")
                try:
                    row, _ = manager.submit(DEFAULT_JOB)
                    poll(lambda: manager.get(row["id"]), lambda status: status["state"] == "failed")
                finally:
                    manager.close()
            with live(root, ("--bundle", bundle, "--license", license_file)) as (origin, token),                     sync_playwright() as playwright, playwright.chromium.launch(**({"channel": os.environ["AQ_PLAYWRIGHT_CHANNEL"]} if os.environ.get("AQ_PLAYWRIGHT_CHANNEL") else {})) as browser:
                page = browser.new_page()
                page.goto(origin + "/#" + token)
                open_context(page, "Intelligence", "Experiment History")
                expect(page.get_by_text("The offline worker failed.", exact=False)).to_be_visible()
