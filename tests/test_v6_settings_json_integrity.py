"""V62-05: ambiguous or non-standard settings JSON must not be rewritten."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from azworxquant.v6 import settings_storage as storage


class SettingsJSONIntegrityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'settings.json'

    def test_duplicate_keys_rejected_without_transform(self):
        for raw in ('{"connector":"a","connector":"b"}', '{"nested":{"a":1,"a":2}}'):
            with self.subTest(raw=raw):
                self.path.write_text(raw, encoding='utf-8')
                transform = Mock(return_value={'connector': 'new'})
                with self.assertRaisesRegex(storage.SettingsReadError, '^settings_read_failed$'):
                    storage.mutate_settings(self.path, transform)
                transform.assert_not_called()
                self.assertEqual(self.path.read_text(encoding='utf-8'), raw)

    def test_nonfinite_input_rejected(self):
        for token in ('NaN', 'Infinity', '-Infinity', '1e999'):
            raw = '{"fixture":' + token + '}'
            with self.subTest(token=token):
                self.path.write_text(raw, encoding='utf-8')
                with self.assertRaises(storage.SettingsReadError):
                    storage.mutate_settings(self.path, lambda _: {})
                self.assertEqual(self.path.read_text(encoding='utf-8'), raw)

    def test_nonfinite_or_nonobject_output_leaves_file_intact(self):
        raw = '{"fixture":"old"}'
        for replacement in ({'fixture': float('nan')}, {'nested': [float('inf')]}, []):
            with self.subTest(replacement=replacement):
                self.path.write_text(raw, encoding='utf-8')
                with self.assertRaisesRegex(storage.SettingsPersistError, '^settings_persist_failed$'):
                    storage.mutate_settings(self.path, lambda _: replacement)
                self.assertEqual(self.path.read_text(encoding='utf-8'), raw)
                self.assertEqual(list(self.path.parent.glob('*.tmp')), [])

    def test_valid_json_preserved(self):
        self.path.write_text('{"nested":{"n":1.5,"s":"ok"}}', encoding='utf-8')
        self.assertTrue(storage.mutate_settings(self.path, lambda raw: {**raw, 'extra': True}))
        import json
        self.assertEqual(json.loads(self.path.read_text(encoding='utf-8')),
                         {'nested': {'n': 1.5, 's': 'ok'}, 'extra': True})
