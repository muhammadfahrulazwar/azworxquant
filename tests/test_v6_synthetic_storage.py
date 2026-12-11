"""C08: deterministic non-market storage verification."""
import unittest
from tools.verify_synthetic_storage import verify


class SyntheticStorageTests(unittest.TestCase):
    def test_repeated_serialization_matches_fixed_digest(self):
        for _ in range(2):
            result = verify(100)
            self.assertEqual(result["records"], 100)
            self.assertEqual(result["integrity"], "ok")
            self.assertEqual(result["sha256"], "b1d139817b17ba881b584ea1fc20849b90944e7a4b44cf97b4d942b36f7e8a17")

    def test_invalid_count_rejected(self):
        for value in (0, -1, 10001, True, "100"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "invalid synthetic record count"):
                verify(value)
