"""Capture desktop and mobile screenshots of the major Workstation_App pages.

Requirement 20.5 of the application-completion spec. The script starts the local
terminal on loopback with a temporary workspace, unlocks it with the one-time
launch token, seeds synthetic research results and paper trades through the
running app, and saves full-page PNGs of eight pages at 1280 and 390 CSS pixels.

Safety:
- Only synthetic fixtures and the paper engine are used. No credential is ever
  entered, no provider configuration is passed, and ``--allow-external`` and
  ``--allow-paid`` are never set. Environment variables whose names look like
  credentials are removed from the terminal subprocess environment.
- The launch token is never printed and is checked to be absent from every page.

Usage (Windows PowerShell, repository root)::

    .venv\\Scripts\\python.exe -m tools.capture_application_screenshots
    .venv\\Scripts\\python.exe -m tools.capture_application_screenshots --channel msedge \\
        --bundle path\\to\\lightweight-charts.standalone.production.js --license path\\to\\LICENSE

Chart assets resolve in this order: ``--bundle``/``--license``, then the
``AQ_LIGHTWEIGHT_BUNDLE``/``AQ_LIGHTWEIGHT_LICENSE`` environment variables, then
``%LOCALAPPDATA%\\AzworxQuant\\m14_session\\lwc``. Without them the pages render
their table fallbacks and the README records that charts were absent.

Depends on the standard library and Playwright only. Exits non-zero on failure.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
from importlib.metadata import PackageNotFoundError, version
import json
import os
from pathlib import Path
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
from typing import Iterator

REPO = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = REPO / "docs" / "v6" / "reports" / "screenshots"
BUNDLE_NAME = "lightweight-charts.standalone.production.js"

# (page id, level-1 heading / navigation link name, file stem)
PAGES = (
    ("overview", "Overview", "overview"),
    ("trading", "Trading Workstation", "trading-workstation"),
    ("intelligence", "Intelligence Hub", "intelligence-hub"),
    ("portfolio", "Portfolio & History", "portfolio-history"),
    ("strategy-lab", "Strategy Research Lab", "strategy-research-lab"),
    ("backtesting", "Backtesting Terminal", "backtesting-terminal"),
    ("connections", "Connections", "connections"),
    ("settings", "Settings", "settings"),
)
# (suffix, viewport width, viewport height)
VIEWPORTS = (("desktop", 1280, 900), ("mobile", 390, 844))
# Pages whose verified data always renders at least one chart when the bundle is served.
CHART_PAGES = {"overview", "trading", "portfolio", "backtesting"}
MIN_PNG_BYTES = 20_000
CREDENTIAL_NAME = re.compile(r"KEY|SECRET|TOKEN|PASSWORD|PASSPHRASE|CREDENTIAL|^AZWORX_", re.I)
JOB_TIMEOUT_MS = 180_000


class CaptureError(RuntimeError):
    """A capture step failed; the message never contains the launch token."""


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def resolve_assets(bundle: str | None, license_file: str | None) -> tuple[Path, Path] | None:
    if bool(bundle) != bool(license_file):
        raise CaptureError("--bundle and --license must be given together")
    candidates = [(bundle, license_file),
                  (os.environ.get("AQ_LIGHTWEIGHT_BUNDLE"), os.environ.get("AQ_LIGHTWEIGHT_LICENSE"))]
    local = os.environ.get("LOCALAPPDATA")
    if local:
        folder = Path(local) / "AzworxQuant" / "m14_session" / "lwc"
        candidates.append((str(folder / BUNDLE_NAME), str(folder / "LICENSE")))
    for index, (b, lic) in enumerate(candidates):
        if b and lic:
            pair = Path(b), Path(lic)
            if pair[0].is_file() and pair[1].is_file():
                return pair
            if index == 0:
                raise CaptureError("the given --bundle or --license file does not exist")
    return None


def clean_env() -> dict[str, str]:
    """Subprocess environment without anything that looks like a credential."""
    return {name: value for name, value in os.environ.items() if not CREDENTIAL_NAME.search(name)}


@contextmanager
def terminal(root: Path, assets: tuple[Path, Path] | None) -> Iterator[tuple[str, str]]:
    port = free_port()
    log = root / "server.log"
    extra: list[str] = []
    if assets:
        extra = ["--bundle", str(assets[0]), "--license", str(assets[1])]
    command = [sys.executable, "-m", "azworxquant.v6.terminal", "--workspace", str(root / "jobs"),
               "--port", str(port), "--no-browser", *extra]
    with log.open("w", encoding="utf-8") as handle:
        process = subprocess.Popen(command, cwd=REPO, env=clean_env(), stdout=handle, stderr=subprocess.STDOUT)
    try:
        deadline = time.monotonic() + 45
        token = None
        while time.monotonic() < deadline:
            match = re.search(r"http://127\.0\.0\.1:\d+/#([A-Za-z0-9_-]+)",
                              log.read_text(encoding="utf-8", errors="replace"))
            if match:
                token = match[1]
                break
            if process.poll() is not None:
                raise CaptureError(f"terminal exited early with code {process.returncode}")
            time.sleep(0.1)
        if token is None:
            raise CaptureError("terminal did not report a launch URL within 45 seconds")
        yield f"http://127.0.0.1:{port}", token
    finally:
        process.terminate()
        try:
            process.wait(timeout=7)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=7)


def remove_tree(path: Path) -> None:
    # Windows may briefly keep the workspace lock handle after the subprocess exits.
    for _ in range(30):
        try:
            shutil.rmtree(path)
            return
        except FileNotFoundError:
            return
        except OSError:
            time.sleep(0.1)
    shutil.rmtree(path, ignore_errors=True)


class App:
    """Authenticated browser page plus same-origin API helpers."""

    def __init__(self, page, origin: str, token: str, charts: bool) -> None:
        self.page, self.origin, self.token, self.charts = page, origin, token, charts
        self.errors: list[str] = []
        page.on("pageerror", lambda error: self.errors.append(str(error)))

    def get(self, path: str):
        response = self.page.request.get(self.origin + path)
        if not response.ok:
            raise CaptureError(f"GET {path} returned {response.status}")
        return response.json()

    def post(self, path: str, body: dict):
        response = self.page.request.post(self.origin + path, data=json.dumps(body), headers={
            "Origin": self.origin, "X-AQ-Local": "1", "Content-Type": "application/json"})
        if not response.ok:
            raise CaptureError(f"POST {path} returned {response.status}")
        return response.json()

    def settle(self) -> None:
        page = self.page
        page.wait_for_load_state("networkidle", timeout=30_000)
        page.wait_for_function("() => document.querySelector('#content')?.getAttribute('aria-busy') === 'false'",
                               timeout=30_000)

    def open(self, page_id: str, name: str) -> None:
        from playwright.sync_api import expect

        page = self.page
        page.goto(f"{self.origin}/#{page_id}")
        page.reload()
        expect(page.get_by_role("heading", level=1, name=name, exact=True)).to_be_visible(timeout=30_000)
        self.settle()

    def wait_job(self, scope) -> None:
        """Wait for the job status line in ``scope`` to reach a terminal state; require completed."""
        status = scope.get_by_role("status").filter(has_text=re.compile(r"^(completed|failed|cancelled)\b"))
        status.first.wait_for(state="visible", timeout=JOB_TIMEOUT_MS)
        text = status.first.inner_text()
        if not text.startswith("completed"):
            raise CaptureError("synthetic job did not complete: " + text[:120])

    def check_page(self, label: str) -> None:
        """The launch token must not be visible and no credential field may hold a value."""
        page = self.page
        if self.token in page.url or self.token in page.inner_text("body"):
            raise CaptureError(f"launch token visible on {label}")
        values = page.evaluate("""() => [...document.querySelectorAll('input, textarea')]
            .filter(node => node.type === 'password' ||
                (node.type !== 'number' && /api-?key|secret|passphrase|password|private/i.test(node.name + node.id)))
            .filter(node => node.value).map(node => node.type + ' ' + (node.id || node.name))""")
        if values:
            raise CaptureError(f"credential-like field holds a value on {label}: {', '.join(values)}")


def seed_paper(app: App) -> dict:
    """Paper trades on the synthetic XAU/USD fixture levels; no external venue is involved."""

    def signal(decision: str, price: str, qty: str, reason: str) -> dict:
        return app.post("/api/trading/signal", {"symbol": "XAU/USD", "decision": decision, "price": price,
                                                "qty": qty, "strategy": "S2", "reason": reason})["result"]

    def approve(result: dict) -> None:
        if result.get("status") != "pending_approval":
            raise CaptureError("semi-auto signal was not queued for approval: " + str(result.get("status")))
        filled = app.post("/api/trading/approve", {"order_id": result["order_id"]})["result"]
        if filled.get("status") != "filled":
            raise CaptureError("paper approval did not fill: " + str(filled.get("status")))

    app.post("/api/trading/mode", {"mode": "semi-auto"})
    approve(signal("BUY", "2645.00", "0.5", "Screenshot capture: semi-auto paper entry"))
    approve(signal("SELL", "2655.00", "0.5", "Screenshot capture: semi-auto paper exit"))
    approve(signal("BUY", "2650.00", "0.5", "Screenshot capture: semi-auto paper entry kept open"))
    app.post("/api/trading/mode", {"mode": "autonomous"})
    steps = [app.post("/api/trading/autonomous/step", {})["step"] for _ in range(10)]
    app.post("/api/trading/mode", {"mode": "semi-auto"})
    pending = signal("BUY", "2650.00", "0.25", "Screenshot capture: intent awaiting approval")
    if pending.get("status") != "pending_approval":
        raise CaptureError("pending paper intent was not queued")
    summary = app.get("/api/trading/summary")
    decisions = [step["decision"] for step in steps]
    return {"steps": len(steps), "decisions": {d: decisions.count(d) for d in sorted(set(decisions))},
            "summary": summary}


def seed_research(app: App) -> None:
    """Offline synthetic jobs started from the UI, one at a time (worker limit 1)."""
    page = app.page
    app.open("backtesting", "Backtesting Terminal")
    page.get_by_role("button", name="Start synthetic job", exact=True).click()
    app.wait_job(page.locator("#content"))
    app.open("council", "AI Research Council")
    page.get_by_role("button", name="Start synthetic job", exact=True).click()
    app.wait_job(page.locator("#content"))
    app.open("strategy-lab", "Strategy Research Lab")
    page.get_by_role("button", name="Run synthetic batch", exact=True).click()
    app.wait_job(page.locator("#content"))
    app.open("overview", "Overview")
    page.get_by_role("button", name="Run complete research preview", exact=True).click()
    page.get_by_role("heading", name="Simulated trades and equity").wait_for(timeout=JOB_TIMEOUT_MS)
    app.settle()


def png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()[:24]
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise CaptureError(f"{path.name} is not a PNG")
    return struct.unpack(">II", data[16:24])


def capture(app: App, output: Path) -> list[dict]:
    page, shots = app.page, []
    for suffix, width, height in VIEWPORTS:
        page.set_viewport_size({"width": width, "height": height})
        for page_id, name, stem in PAGES:
            app.open(page_id, name)
            if page_id == "trading":
                chart = page.locator(".ws-chart")
                chart.get_by_label("Series", exact=True).select_option("paper")
                chart.locator(".chart-frame[data-fill-markers]:not([data-fill-markers='0'])").wait_for()
            if page_id == "intelligence":
                row = page.get_by_text("View observation", exact=True).first
                row.wait_for()
                row.click()
                if page.get_by_text("View error", exact=True).count():
                    raise CaptureError("the deterministic Council displayed an error label")
            if app.charts and page_id in CHART_PAGES:
                page.locator("#content .chart canvas, #content .ws-chart canvas").first.wait_for(
                    state="visible", timeout=20_000)
            page.wait_for_timeout(800)  # let charts finish their first paint
            if page.evaluate("document.scrollingElement.scrollWidth > document.scrollingElement.clientWidth"):
                raise CaptureError(f"{name} scrolls horizontally at {width}px")
            app.check_page(f"{name} at {width}px")
            path = output / f"{stem}-{suffix}.png"
            page.screenshot(path=str(path), full_page=True, animations="disabled")
            size = path.stat().st_size
            dims = png_size(path)
            if size < MIN_PNG_BYTES or dims[0] != width or dims[1] < height:
                raise CaptureError(f"{path.name} looks wrong: {size} bytes, {dims[0]}x{dims[1]}")
            shots.append({"file": path.name, "page": name, "variant": suffix, "width": width,
                          "bytes": size, "dims": dims})
    return shots


def git_base() -> str:
    try:
        head = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, text=True).strip()
        dirty = subprocess.check_output(["git", "status", "--porcelain"], cwd=REPO, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return f"`{head}` + uncommitted working tree" if dirty else f"`{head}`"


def write_readme(output: Path, shots: list[dict], meta: dict) -> None:
    summary = meta["paper"]["summary"]
    lines = [
        "# Workstation_App screenshots",
        "",
        "Desktop and mobile captures of the eight major pages (Requirement 20.5), produced by",
        "`tools/capture_application_screenshots.py` from the running local terminal.",
        "",
        f"- Captured: {meta['captured']} UTC",
        f"- Code base: {meta['base']} on branch `{meta['branch']}`",
        f"- Browser: {meta['browser']} (Playwright {meta['playwright']}), reduced motion, device scale factor 1",
        f"- Chart bundle: {meta['charts']}",
        "- Viewports: desktop 1280×900, mobile 390×844; every PNG is a full-page capture",
        "- Terminal: loopback `127.0.0.1`, temporary workspace, no provider configuration, "
        "no `--allow-external`, no `--allow-paid`, no credential entered",
        "",
        "## Data shown",
        "",
        "Research and execution results use synthetic fixtures and paper fills. The watchlist may",
        "show a public read-only quote when CCXT is available.",
        "",
        "- Research (SYNTHETIC): one Backtesting Terminal job (S1, reference engine, XAU/USD synthetic fixture),",
        "  one offline AI Research Council job, one default Strategy Research Lab synthetic batch, and one",
        "  Overview \"Run complete research preview\" deterministic offline orchestrator cycle.",
        "- Paper trading (PAPER): semi-auto XAU/USD intents BUY 0.5 at 2645.00, SELL 0.5 at 2655.00 and",
        "  BUY 0.5 at 2650.00, each approved; then "
        f"{meta['paper']['steps']} deterministic autonomous runner steps on the synthetic feed "
        f"(decisions: {', '.join(f'{k} {v}' for k, v in meta['paper']['decisions'].items())}); then one semi-auto",
        "  BUY 0.25 intent left pending approval. Intent prices are synthetic fixture levels; paper fills",
        "  include the configured fee and slippage.",
        "- Trading Workstation shows the Paper fills series, built from filled orders of the selected",
        "  instrument using execution prices and execution-time UTC buckets.",
        f"- Paper account at capture: equity {summary.get('equity', '—')} USD, cash "
        f"{summary.get('cash_balance', '—')} USD, mode {summary.get('operating_mode', '—')}.",
        "- Watchlist BTC/USDT: read by the app's own public read-only market path; it shows",
        f"  \"{meta['btc']}\" in these captures.",
        "",
        "## Files",
        "",
        "| File | Page | Width | Size (bytes) | Pixels |",
        "| --- | --- | --- | ---: | --- |",
    ]
    for shot in shots:
        lines.append(f"| `{shot['file']}` | {shot['page']} | {shot['variant']} {shot['width']}px | "
                     f"{shot['bytes']} | {shot['dims'][0]}×{shot['dims'][1]} |")
    lines.append("")
    (output / "README.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def run(args: argparse.Namespace) -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright is required: install the pinned terminal dev dependencies.", file=sys.stderr)
        return 2
    assets = resolve_assets(args.bundle, args.license)
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix="aq-screens-"))
    try:
        with terminal(temp, assets) as (origin, token), sync_playwright() as playwright:
            launch = {"channel": args.channel} if args.channel else {}
            browser = playwright.chromium.launch(**launch)
            try:
                context = browser.new_context(viewport={"width": 1280, "height": 900},
                                              reduced_motion="reduce", device_scale_factor=1)
                page = context.new_page()
                app = App(page, origin, token, charts=assets is not None)
                page.goto(f"{origin}/#{token}")
                page.get_by_role("heading", level=1, name="Overview", exact=True).wait_for(timeout=30_000)
                app.settle()
                print("Seeding paper trades…", flush=True)
                paper = seed_paper(app)
                print("Running synthetic research jobs…", flush=True)
                seed_research(app)
                print("Capturing screenshots…", flush=True)
                shots = capture(app, output)
                watch = app.get("/api/trading/watchlist")
                btc = next((i for i in watch["instruments"] if i["symbol"] == "BTC/USDT"), {})
                btc_state = ("price available (READ-ONLY MARKET)" if btc.get("status") == "ok"
                             else "Unavailable")
                if app.errors:
                    raise CaptureError(f"{len(app.errors)} page error(s): " + "; ".join(app.errors)[:400])
                browser_name = f"{'Microsoft Edge' if args.channel == 'msedge' else 'Chromium'} {browser.version}"
                context.close()
            finally:
                browser.close()
    except Exception as error:  # noqa: BLE001 - report every failure without the launch token
        text = re.sub(r"#[A-Za-z0-9_-]{20,}", "#<redacted>", f"{type(error).__name__}: {error}")
        print("Capture failed:", text[:2000], file=sys.stderr)
        return 1
    finally:
        remove_tree(temp)
    try:
        playwright_version = version("playwright")
    except PackageNotFoundError:
        playwright_version = "unknown"
    charts = "absent (table fallbacks shown)"
    if assets:
        digest = hashlib.sha256(assets[0].read_bytes()).hexdigest()
        charts = f"served (`{assets[0].name}`, SHA-256 `{digest}`)"
    branch = subprocess.run(["git", "branch", "--show-current"], cwd=REPO, text=True,
                            capture_output=True).stdout.strip() or "unknown"
    write_readme(output, shots, {
        "captured": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), "base": git_base(), "branch": branch,
        "browser": browser_name, "playwright": playwright_version, "charts": charts, "paper": paper, "btc": btc_state,
    })
    for shot in shots:
        print(f"{shot['file']}: {shot['bytes']} bytes, {shot['dims'][0]}x{shot['dims'][1]}")
    print(f"Saved {len(shots)} screenshots and README.md to {output}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="folder for the PNGs and README.md")
    parser.add_argument("--channel", default="msedge",
                        help="Playwright browser channel (default msedge); pass '' for bundled Chromium")
    parser.add_argument("--bundle", help="verified Lightweight Charts standalone bundle")
    parser.add_argument("--license", help="license file shipped with the bundle")
    try:
        return run(parser.parse_args())
    except CaptureError as error:
        print("Capture failed:", error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
