"""CR-04/V62-05: saved AI URL syntax without authorizing any connection."""
import unittest

from azworxquant.v6 import settings_urls


class SettingsAIURLSyntaxTests(unittest.TestCase):
    def test_rejects_gateway_incompatible_delimiters_without_reflection(self):
        validate = getattr(settings_urls, 'validate_ai_base_url', settings_urls.validate_http_url)
        for value in ('http://localhost:20128/v1?fixture=secret', 'http://localhost:20128/v1#fixture',
                      'http://localhost:20128/v1?', 'http://localhost:20128/v1#',
                      'http://localhost:20128/%76%31', 'http://localhost:20128/v1;fixture',
                      'http://localhost:20128/v1/../v2', 'http://localhost:20128/v1\\fixture',
                      'http://localhost:20128/vé'):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, r'^Invalid HTTP\(S\) URL$'):
                validate(value)

    def test_keeps_valid_syntax_without_network_approval(self):
        validate = getattr(settings_urls, 'validate_ai_base_url', settings_urls.validate_http_url)
        for value in ('http://localhost:20128/v1', 'http://127.0.0.1:20128/v1/',
                      'http://[::1]:20128/v1', 'https://example.invalid/api/v1'):
            with self.subTest(value=value):
                self.assertEqual(validate(value), value)
        self.assertEqual(validate(' ', allow_empty=True), '')
