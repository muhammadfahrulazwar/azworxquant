"""Legacy settings reader and writer share strict JSON syntax."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from azworxquant.v6 import settings_storage as storage


class SettingsReadBoundaryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'settings.json'

    def test_absent_and_valid_objects(self):
        self.assertEqual(storage.read_settings(self.path), {})
        self.assertFalse(self.path.exists())
        raw = '{"nested":{"n":1.25},"fixture":"valid"}'
        self.path.write_text(raw, encoding='utf-8')
        self.assertEqual(storage.read_settings(self.path), json.loads(raw))
        self.assertEqual(self.path.read_text(encoding='utf-8'), raw)

    def test_both_read_and_write_reject_invalid_object_without_disclosure(self):
        for raw in ('{"fixture":"private-fixture","fixture":"other"}', '{"x":1e999}',
                    '{"x":NaN}', '["private-fixture"]', '{broken'):
            with self.subTest(raw=raw):
                self.path.write_text(raw, encoding='utf-8')
                transform = Mock(return_value={})
                with self.assertRaisesRegex(storage.SettingsReadError, '^settings_read_failed$') as error:
                    storage.read_settings(self.path)
                self.assertNotIn('private-fixture', str(error.exception))
                with self.assertRaisesRegex(storage.SettingsReadError, '^settings_read_failed$'):
                    storage.mutate_settings(self.path, transform)
                transform.assert_not_called()
                self.assertEqual(self.path.read_text(encoding='utf-8'), raw)


    def test_writer_does_not_create_a_document_the_reader_cannot_load(self):
        self.path.write_text('{"fixture":"original"}', encoding="utf-8")
        original = self.path.read_bytes()
        with self.assertRaisesRegex(storage.SettingsPersistError, "^settings_persist_failed$"):
            storage.mutate_settings(self.path, lambda raw: {"fixture": "x" * storage.MAX_SETTINGS_BYTES})
        self.assertEqual(self.path.read_bytes(), original)

    def test_invalid_utf8_cannot_authorize_or_mutate_settings(self):
        raw = b'{"fixture":"\xff"}'
        self.path.write_bytes(raw)
        transform = Mock(return_value={})
        with self.assertRaisesRegex(storage.SettingsReadError, "^settings_read_failed$"):
            storage.read_settings(self.path)
        with self.assertRaisesRegex(storage.SettingsReadError, "^settings_read_failed$"):
            storage.mutate_settings(self.path, transform)
        transform.assert_not_called()
        self.assertEqual(storage.read_risk_projection(self.path), {})
        self.assertEqual(self.path.read_bytes(), raw)
