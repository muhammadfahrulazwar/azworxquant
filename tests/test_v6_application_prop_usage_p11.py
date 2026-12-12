# Feature: application-completion, Property 11: Usage aggregation equals the reference model and is read-only
# Validates: Requirements 12.3
"""Property test: ``usage_summary`` matches a pure-Python reference and never mutates ``jobs.sqlite``."""

from contextlib import closing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest

from azworxquant.v6.terminal_broker import BROKER_COLUMNS, usage_summary

try:
    from hypothesis import HealthCheck, given, settings, strategies as st
except ImportError:  # pragma: no cover - exercised only without dev dependencies
    if os.environ.get("AQ_REQUIRE_TERMINAL") == "1":
        raise
    raise unittest.SkipTest("hypothesis is not installed")

BASE_DDL = """CREATE TABLE broker_reservations(
    job_id TEXT, fingerprint TEXT, provider TEXT, subscription TEXT,
    tokens INTEGER NOT NULL, cost INTEGER NOT NULL, overage INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (job_id, fingerprint))"""
SAFE = "abcdefghijklmnopqrstuvwxyz0123456789-_"
amount = st.integers(min_value=0, max_value=10**9)
optional = st.one_of(st.none(), amount)
provider = st.one_of(
    st.sampled_from(["gateway", "custom-a", "custom-b", "p"]),
    st.text(alphabet=SAFE, min_size=1, max_size=8),
)
row = st.fixed_dictionaries({
    "job_id": st.text(alphabet=SAFE, min_size=1, max_size=6),
    "fingerprint": st.text(alphabet=SAFE, min_size=1, max_size=6),
    "provider": provider,
    "subscription": st.one_of(st.none(), st.sampled_from(["sub-a", "sub-b"])),
    "tokens": amount,
    "cost": amount,
    "overage": st.sampled_from([0, 1]),
    "charged_tokens": optional,
    "reasoning_tokens": optional,
    "charged_nano_usd": optional,
})
rows = st.lists(row, max_size=25, unique_by=lambda r: (r["job_id"], r["fingerprint"]))
BASE = ("job_id", "fingerprint", "provider", "subscription", "tokens", "cost", "overage")
OPTIONAL = ("charged_tokens", "reasoning_tokens", "charged_nano_usd")


def build(database, data, legacy):
    with closing(sqlite3.connect(database)) as db, db:
        db.execute(BASE_DDL)
        if not legacy:
            for key, kind in BROKER_COLUMNS.items():
                db.execute(f"ALTER TABLE broker_reservations ADD COLUMN {key} {kind}")
        columns = BASE if legacy else BASE + OPTIONAL
        if data:
            db.executemany(
                f"INSERT INTO broker_reservations({','.join(columns)}) VALUES ({','.join('?' * len(columns))})",
                [tuple(r[c] for c in columns) for r in data],
            )


def reference(data, legacy):
    groups = {}
    for r in data:
        g = groups.setdefault(r["provider"], dict.fromkeys(
            ("requests", "reserved_tokens", "charged_tokens", "reasoning_tokens", "charged_nano_usd"), 0))
        charged = None if legacy else r["charged_tokens"]
        reasoning = None if legacy else r["reasoning_tokens"]
        nano = None if legacy else r["charged_nano_usd"]
        g["requests"] += 1
        g["reserved_tokens"] += r["tokens"]
        g["charged_tokens"] += r["tokens"] if charged is None else charged
        g["reasoning_tokens"] += reasoning or 0
        g["charged_nano_usd"] += r["cost"] if nano is None else nano
    return [{"provider": name, **groups[name]} for name in sorted(groups)]


class UsageAggregationProperty(unittest.TestCase):
    @settings(max_examples=200, deadline=None, derandomize=True, database=None,
              suppress_health_check=[HealthCheck.too_slow])
    @given(data=rows, legacy=st.booleans())
    def test_usage_summary_matches_reference_and_is_read_only(self, data, legacy):
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp).resolve() / "jobs.sqlite"
            build(database, data, legacy)
            before = database.read_bytes()
            summary = usage_summary(database)
            self.assertEqual(database.read_bytes(), before)
            for suffix in ("-journal", "-wal", "-shm"):
                self.assertFalse(Path(str(database) + suffix).exists(), suffix)
            self.assertEqual(summary, reference(data, legacy))
            if not data:
                self.assertEqual(summary, [])
            for entry in summary:
                for key, value in entry.items():
                    if key != "provider":
                        self.assertIs(type(value), int, key)


if __name__ == "__main__":
    unittest.main()
