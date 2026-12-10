"""Persisted endpoint validation uses local synthetic settings only."""
import json
import os
from importlib.util import find_spec
from pathlib import Path
import tempfile
import unittest


class LegacySettingsBoundaryTests(unittest.TestCase):
    def setUp(self):
        if find_spec('fastapi') is None or find_spec('uvicorn') is None:
            if os.environ.get('AQ_REQUIRE_TERMINAL') == '1':
                self.fail('pinned terminal dependencies required')
            self.skipTest('optional terminal dependencies unavailable')
        from azworxquant.v6 import terminal_trading
        self.load = terminal_trading._load_operational_settings
        self.migrate = terminal_trading._strip_legacy_plaintext_secrets
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'settings.json'

    def test_invalid_json_does_not_silently_load_defaults(self):
        for raw in ('{broken', '{"ai_base_url":"one","ai_base_url":"two"}', '{"x":NaN}'):
            with self.subTest(raw=raw):
                self.path.write_text(raw, encoding='utf-8')
                with self.assertRaisesRegex(ValueError, '^settings_read_failed$'):
                    self.load(self.path)
                self.assertEqual(self.path.read_text(encoding='utf-8'), raw)

    def test_legacy_invalid_endpoints_rejected_without_reflection(self):
        for key, value in (('ai_base_url', 'http://localhost:20128/v1?fixture=private-fixture'),
                           ('solana_rpc_url', 'https://user:private-fixture@example.invalid'),
                           ('ai_base_url', False)):
            with self.subTest(key=key):
                raw = json.dumps({key: value})
                self.path.write_text(raw, encoding='utf-8')
                with self.assertRaisesRegex(ValueError, '^invalid persisted settings endpoint$') as error:
                    self.load(self.path)
                self.assertNotIn('private-fixture', str(error.exception))
                self.assertEqual(self.path.read_text(encoding='utf-8'), raw)

    def test_valid_loopback_and_existing_risk_object_remain_compatible(self):
        data = {'ai_base_url': 'http://[::1]:20128/v1', 'risk': {'max_drawdown_pct': '10'},
                'ai_api_key': 'fixture-legacy'}
        self.path.write_text(json.dumps(data), encoding='utf-8')
        result = self.load(self.path)
        self.assertEqual(self.path.read_text(encoding='utf-8'), json.dumps(data))
        self.assertTrue(self.migrate(self.path))
        self.assertEqual(result['ai_base_url'], data['ai_base_url'])
        self.assertEqual(result['risk'], data['risk'])
        self.assertNotIn('ai_api_key', result)
        self.assertNotIn('fixture-legacy', self.path.read_text(encoding='utf-8'))
