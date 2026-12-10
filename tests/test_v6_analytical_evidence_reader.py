"""V6.3 finding 2.1: package-owned synthetic evidence reader."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from azworxquant.v6.analytical_evidence import read_benchmark


class AnalyticalEvidenceReaderTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.report = {"schema": 1, "generator": "xau-synthetic-v1", "synthetic": True,
                       "measurements": []}

    def publish(self, data):
        path = self.root / ("benchmark-" + sha256(data).hexdigest() + ".json")
        path.write_bytes(data)
        return path

    def test_existing_identity_and_payload(self):
        raw = json.dumps(self.report).encode("utf-8")
        self.assertEqual(read_benchmark(self.publish(raw)), self.report)

    def test_rejects_tamper_and_oversized_data(self):
        path = self.publish(json.dumps(self.report).encode("utf-8"))
        path.write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            read_benchmark(path)
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            read_benchmark(self.publish(b"x" * (256 * 1024 + 1)))

    def test_rejects_other_provenance_even_with_matching_digest(self):
        for patch in ({"schema": 2}, {"generator": "other"}, {"synthetic": False}):
            with self.subTest(patch=patch):
                raw = json.dumps({**self.report, **patch}).encode("utf-8")
                with self.assertRaisesRegex(ValueError, "expected a synthetic benchmark report"):
                    read_benchmark(self.publish(raw))
