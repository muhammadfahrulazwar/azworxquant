"""Live coverage for the Design_System runtime asset served by the terminal."""

from pathlib import Path
import tempfile
import unittest
import urllib.request

from test_v6_mission18 import REPO, live

UI_ASSET = REPO / "azworxquant/v6/terminal_assets/ui.js"


class ApplicationAssetTests(unittest.TestCase):
    def test_ui_asset_is_served_unauthenticated_with_security_headers(self):
        with tempfile.TemporaryDirectory() as tmp, live(Path(tmp)) as (origin, _token):
            # No session cookie: only /api/ paths require authentication.
            with urllib.request.urlopen(origin + "/assets/ui.js", timeout=12) as response:
                status, headers, body = response.status, response.headers, response.read()
            self.assertEqual(status, 200)
            self.assertEqual(headers.get_content_type(), "text/javascript")
            self.assertEqual(body, UI_ASSET.read_bytes())
            self.assertIn(b"window.AQ", body)
            self.assertIn(b"Object.defineProperty(window, 'AQ'", body)
            self.assertIn("script-src 'self'", headers["Content-Security-Policy"])
            self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
            self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(headers["Cache-Control"], "no-store")


if __name__ == "__main__":
    unittest.main()
