"""Read-only AI gateway usage aggregation for the Intelligence Hub."""

from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from azworxquant.v6.terminal_broker import usage_summary
from tests.test_v6_mission18 import Client, live

FULL_SCHEMA = """CREATE TABLE broker_reservations(
    job_id TEXT, fingerprint TEXT, provider TEXT, subscription TEXT,
    tokens INTEGER NOT NULL, cost INTEGER NOT NULL, overage INTEGER NOT NULL DEFAULT 0,
    estimated_tokens INTEGER, reported_tokens INTEGER, reasoning_tokens INTEGER,
    charged_tokens INTEGER, reported_cost_nano_usd INTEGER, charged_nano_usd INTEGER,
    usage_state TEXT, requested_model TEXT, returned_model TEXT, latency_ms REAL,
    PRIMARY KEY (job_id, fingerprint))"""
LEGACY_SCHEMA = """CREATE TABLE broker_reservations(
    job_id TEXT, fingerprint TEXT, provider TEXT, subscription TEXT,
    tokens INTEGER NOT NULL, cost INTEGER NOT NULL, overage INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (job_id, fingerprint))"""


def build(path, schema, rows=(), columns="job_id,fingerprint,provider,tokens,cost"):
    with closing(sqlite3.connect(path)) as db, db:
        if schema:
            db.execute(schema)
        if not rows:
            return
        marks = ",".join("?" * len(columns.split(",")))
        db.executemany(f"INSERT INTO broker_reservations({columns}) VALUES ({marks})", rows)


class UsageSummaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name).resolve() / "jobs.sqlite"

    def tearDown(self):
        self.temp.cleanup()

    def test_aggregates_across_jobs_with_unreconciled_rows(self):
        columns = "job_id,fingerprint,provider,tokens,cost,charged_tokens,reasoning_tokens,charged_nano_usd"
        build(self.database, FULL_SCHEMA, [
            ("a" * 32, "f1", "gateway", 3000, 10, 2500, 100, 7),
            ("a" * 32, "f2", "gateway", 2000, 5, None, None, None),
            ("b" * 32, "f1", "gateway", 4000, 0, 2749, 169, 0),
            ("b" * 32, "f2", "custom-a", 1000, 3, None, 20, None),
        ], columns)
        before = self.database.read_bytes()
        summary = usage_summary(self.database)
        self.assertEqual(summary, [
            {"provider": "custom-a", "requests": 1, "reserved_tokens": 1000, "charged_tokens": 1000,
             "reasoning_tokens": 20, "charged_nano_usd": 3},
            {"provider": "gateway", "requests": 3, "reserved_tokens": 9000, "charged_tokens": 7249,
             "reasoning_tokens": 269, "charged_nano_usd": 12},
        ])
        for row in summary:
            self.assertTrue(all(type(row[key]) is int for key in row if key != "provider"))
        self.assertEqual(self.database.read_bytes(), before)
        self.assertFalse(Path(str(self.database) + "-journal").exists())

    def test_legacy_table_without_reconciliation_columns(self):
        build(self.database, LEGACY_SCHEMA, [("a" * 32, "f1", "gateway", 512, 4),
                                             ("a" * 32, "f2", "gateway", 256, 0)])
        self.assertEqual(usage_summary(self.database), [
            {"provider": "gateway", "requests": 2, "reserved_tokens": 768, "charged_tokens": 768,
             "reasoning_tokens": 0, "charged_nano_usd": 4},
        ])

    def test_absent_or_empty_table_returns_no_rows(self):
        build(self.database, "CREATE TABLE jobs(id TEXT)")
        self.assertEqual(usage_summary(self.database), [])
        self.database.unlink()
        build(self.database, FULL_SCHEMA)
        self.assertEqual(usage_summary(self.database), [])

    def test_missing_file_is_never_created(self):
        with self.assertRaises(sqlite3.OperationalError):
            usage_summary(self.database)
        self.assertFalse(self.database.exists())

    def test_connection_is_read_only(self):
        build(self.database, LEGACY_SCHEMA, [("a" * 32, "f1", "gateway", 1, 1)])
        with closing(sqlite3.connect(self.database.as_uri() + "?mode=ro", uri=True)) as db:
            with self.assertRaises(sqlite3.OperationalError):
                db.execute("DELETE FROM broker_reservations")
        self.assertEqual(usage_summary(self.database)[0]["requests"], 1)


class UsageEndpointTests(unittest.TestCase):
    def test_fresh_workspace_is_empty_and_requires_session(self):
        with tempfile.TemporaryDirectory() as temp, live(Path(temp)) as (origin, token):
            anonymous = Client(origin)
            self.assertEqual(anonymous.call("/providers/usage"), (401, {"error": "authentication_required"}))
            client = Client(origin)
            client.login(token)
            self.assertEqual(client.call("/providers/usage"), (200, {"status": "empty", "providers": []}))
            ledger = Path(temp) / "jobs" / "jobs.sqlite"
            before = ledger.read_bytes()
            self.assertEqual(client.call("/providers/usage")[0], 200)
            self.assertEqual(ledger.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
