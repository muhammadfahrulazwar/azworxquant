"""Route allowlist for the application-completion terminal (Requirement 19.5).

The terminal's ``(method, path)`` route set must equal the ``0286112`` baseline
recorded in ``fixtures_v6_routes_0286112.json`` plus exactly the six read/risk
routes this feature adds. Any new order, signing, transfer, or live-execution
route therefore fails this test until it is reviewed and listed here.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path

BASELINE_FILE = Path(__file__).resolve().parent / "fixtures_v6_routes_0286112.json"

ADDITIONS = frozenset({
    ("GET", "/api/trading/risk"),
    ("POST", "/api/trading/risk"),
    ("GET", "/api/v1/market/candles"),
    ("GET", "/api/trading/watchlist"),
    ("GET", "/api/v1/providers/usage"),
    ("GET", "/assets/ui.js"),
})

# Path tokens that would indicate broker order placement, signing, fund movement,
# or live execution. Paths are split on "/", "-", "_", "." and braces, so
# "/api/trading/signal" yields the token "signal", not "sign".
FORBIDDEN_TOKENS = frozenset({
    "order", "orders", "place", "submit", "execute", "execution", "broker", "live",
    "sign", "signing", "signature", "withdraw", "withdrawal", "transfer", "deposit",
    "wallet", "private", "privatekey", "key", "keys", "seed", "mnemonic", "leverage", "margin",
    "short", "send", "swap",
})


def require_terminal() -> None:
    if find_spec("fastapi") is None:
        if os.environ.get("AQ_REQUIRE_TERMINAL") == "1":
            raise AssertionError("pinned terminal dependencies required")
        raise unittest.SkipTest("optional terminal dependencies unavailable")


def load_baseline() -> frozenset[tuple[str, str]]:
    document = json.loads(BASELINE_FILE.read_text(encoding="utf-8"))
    routes = [tuple(entry) for entry in document["routes"]]
    if document.get("commit") != "0286112" or len(routes) != len(set(routes)):
        raise AssertionError("baseline route fixture is malformed")
    return frozenset(routes)


def current_routes() -> frozenset[tuple[str, str]]:
    require_terminal()
    from azworxquant.v6.terminal import create_app

    with tempfile.TemporaryDirectory() as temp:
        app = create_app(Path(temp) / "workspace", port=8765, bootstrap_token="t" * 43)
        unmethoded = [route for route in app.routes if not getattr(route, "methods", None)]
        if unmethoded:
            raise AssertionError(f"routes without methods (mounts/websockets) are not allowed: {unmethoded}")
        return frozenset((method, route.path) for route in app.routes for method in route.methods)


def tokens(path: str) -> set[str]:
    return {part for part in re.split(r"[/\-_.{}]+", path.lower()) if part}


class RouteAllowlistTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.baseline = load_baseline()
        cls.routes = current_routes()

    def test_baseline_fixture_is_consistent(self) -> None:
        self.assertEqual(len(self.baseline), 64)
        self.assertTrue(ADDITIONS.isdisjoint(self.baseline))
        for method, path in self.baseline:
            self.assertIn(method, {"GET", "HEAD", "POST"})
            self.assertTrue(path.startswith("/"), path)

    def test_route_set_is_baseline_plus_exact_additions(self) -> None:
        self.assertEqual(sorted(self.routes - self.baseline - ADDITIONS), [], "unapproved routes")
        self.assertEqual(sorted(self.baseline - self.routes), [], "baseline routes removed")
        self.assertEqual(sorted(ADDITIONS - self.routes), [], "expected additions missing")
        self.assertEqual(self.routes, self.baseline | ADDITIONS)

    def test_no_order_signing_or_live_execution_paths(self) -> None:
        for method, path in sorted(self.routes):
            hits = tokens(path) & FORBIDDEN_TOKENS
            self.assertFalse(hits, f"{method} {path} contains {sorted(hits)}")

    def test_additions_are_read_only_except_risk_tightening(self) -> None:
        posts = {path for method, path in ADDITIONS if method == "POST"}
        self.assertEqual(posts, {"/api/trading/risk"})
        self.assertFalse({method for method, _ in self.routes} - {"GET", "HEAD", "POST"})


if __name__ == "__main__":
    unittest.main()
