"""V6.3 V62-05 / CR-04: saved endpoint syntax, no credential reflection."""
import unittest

from azworxquant.v6.settings_urls import validate_http_url


class SettingsURLIntegrityTests(unittest.TestCase):
    def test_existing_loopback_and_https_syntax(self):
        for value in ("http://localhost:20128/v1", "http://127.0.0.1:20128/v1",
                      "http://[::1]:20128/v1", "https://example.invalid/rpc"):
            with self.subTest(value=value):
                self.assertEqual(validate_http_url(value), value)
        self.assertEqual(validate_http_url("  ", allow_empty=True), "")
        with self.assertRaisesRegex(ValueError, "URL cannot be empty"):
            validate_http_url("")

    def test_rejects_userinfo(self):
        for value in ("https://fixture-user:fixture-secret@example.invalid/rpc",
                      "http://fixture-user@localhost:20128/v1", "https://@example.invalid"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, r"^Invalid HTTP\(S\) URL$"):
                validate_http_url(value)

    def test_invalid_url_errors_are_constant(self):
        for value in ("ftp://fixture-secret@example.invalid", "http://[fixture-secret",
                      "http://:123", "http://localhost:bad", "http://localhost:0",
                      "http://localhost:", "http://local\nhost:123"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, r"^Invalid HTTP\(S\) URL$"):
                validate_http_url(value)
