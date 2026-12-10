"""Settings POST must reject invalid gateway syntax without writing secrets."""
from asyncio import run
from pathlib import Path
import tempfile
import unittest

from test_v6_application_risk import require_terminal, _endpoint


class SettingsAIURLRouteTests(unittest.TestCase):
    def test_invalid_url_leaves_saved_settings_and_session_unchanged(self):
        require_terminal()
        from fastapi import FastAPI
        from azworxquant.v6 import terminal_trading as tt

        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            app = FastAPI()
            session = {"ai_api_key": "fixture-old"}
            tt.mount_trading(app, workspace, session_secrets=session)
            save = _endpoint(app, "/api/trading/settings", "POST")
            settings = workspace / "trading_settings.json"
            self.assertEqual(run(save(tt.SettingsUpdate(ai_api_key="***"))).status_code, 200)
            previous = settings.read_bytes()
            for invalid in ("http://localhost:20128/v1?fixture=secret", "http://localhost:20128/v1#fixture"):
                reply = run(save(tt.SettingsUpdate(ai_base_url=invalid, ai_api_key="fixture-new")))
                self.assertEqual(reply.status_code, 400)
                self.assertNotIn(invalid.encode(), reply.body)
                self.assertEqual(settings.read_bytes(), previous)
                self.assertEqual(session, {"ai_api_key": "fixture-old"})
