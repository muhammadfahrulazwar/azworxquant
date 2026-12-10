"""Clean installed Terminal smoke using existing pinned optional dependencies."""
from http.cookiejar import CookieJar
import json
import os
from pathlib import Path
import re
import socket
import subprocess
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPCookieProcessor, ProxyHandler, Request


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def verify_terminal(py, outside, installed, expected, wheelhouse, lock, env):
    subprocess.run([py, "-I", "-m", "pip", "install", "--no-index", "--find-links",
                    str(wheelhouse), "--no-deps", "--require-hashes", "-r", str(lock)],
                   cwd=outside, env=env, check=True, timeout=180)
    subprocess.run([py, "-I", "-m", "pip", "check"], cwd=outside, env=env,
                   check=True, timeout=30)
    safe_env = {k: v for k, v in env.items() if k.upper() in {
        "PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR", "LANG", "LC_ALL",
    }}
    safe_env.update(AQ_MODE="paper", PYTHONUTF8="1", HF_HUB_OFFLINE="1",
                    TRANSFORMERS_OFFLINE="1")
    subprocess.run([py, "-I", "-m", "azworxquant.v6.terminal", "--help"],
                   cwd=outside, env=safe_env, check=True, capture_output=True, timeout=30)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    origin = f"http://127.0.0.1:{port}"
    workspace = outside / "installed-terminal"
    logfile = outside / "terminal-startup.log"
    opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))

    def request(path, body=None):
        headers = {}
        if body is not None:
            headers = {"Origin": origin, "X-AQ-Local": "1", "Content-Type": "application/json"}
        with opener.open(Request(origin + path, data=body, headers=headers), timeout=12) as response:
            return response.read()

    with logfile.open("w", encoding="utf-8") as log:
        process = subprocess.Popen([py, "-I", "-m", "azworxquant.v6.terminal", "--workspace",
                                    str(workspace), "--port", str(port), "--no-browser"],
                                   cwd=outside, env=safe_env, stdin=subprocess.DEVNULL,
                                   stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = monotonic() + 15
            pattern = re.compile(rf"http://127\.0\.0\.1:{port}/#([A-Za-z0-9_-]+)")
            token = None
            while monotonic() < deadline:
                require(process.poll() is None, "installed Terminal exited before readiness")
                match = pattern.search(logfile.read_text(encoding="utf-8", errors="replace"))
                if match:
                    token = match.group(1)
                    break
                sleep(.06)
            require(token is not None, "installed Terminal readiness timed out")
            try:
                request("/api/v1/health")
            except HTTPError as error:
                require(error.code == 401, "unexpected unauthenticated health result")
            else:
                raise RuntimeError("installed Terminal accepted unauthenticated request")
            request("/api/v1/session", json.dumps({"token": token}).encode())
            health = json.loads(request("/api/v1/health"))
            require(health["status"] == "ready" and health["external_inference"] is False,
                    "unsafe installed health result")
            security = json.loads(request("/api/v1/security"))["data"]
            require(security["historical_execution"] is False and
                    security["provider_inference"] == "offline-only" and
                    security["paid_authorized"] is False, "installed admission boundary changed")
            datasets = json.loads(request("/api/v1/datasets"))["data"]
            require(len(datasets) == 1 and datasets[0]["scope"] == "synthetic" and
                    datasets[0]["visible_partition"] == "development", "installed dataset unavailable")
            providers = json.loads(request("/api/v1/providers"))["data"]
            require(providers["terminal_inference"] == "offline-only" and
                    all(not p["enabled"] and not p["credential_configured"] for p in providers["profiles"]),
                    "installed provider example not disabled")
            for path in ("/", "/assets/terminal.css", "/assets/terminal.js",
                         "/assets/trading_ui.js", "/assets/ui.js"):
                name = "index.html" if path == "/" else path.rsplit("/", 1)[1]
                require(request(path) == expected["azworxquant/v6/terminal_assets/" + name],
                        "installed static asset differs")
            # No requests to live quotes, connectors, external inference, or research jobs.
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=7)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=7)
                    raise RuntimeError("installed Terminal did not exit on termination") from None
    # Verify OS ownership can be reacquired after process exit. Windows termination
    # is not proof of graceful lifespan shutdown.
    subprocess.run([py, "-I", "-c",
                    "from pathlib import Path; from azworxquant.v6.terminal_jobs import acquire_workspace_owner; "
                    "import sys; owner=acquire_workspace_owner(Path(sys.argv[1])); owner.close()",
                    str(workspace)], cwd=outside, env=safe_env, check=True, timeout=30)
    print("PASS: installed Terminal CLI, authenticated local diagnostics, synthetic dataset, disabled provider example, static bytes, process exit and ownership reacquisition")
