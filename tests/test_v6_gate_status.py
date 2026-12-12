"""No-input status contract: age is not admission, no external calls."""
from datetime import datetime, timedelta, timezone
import unittest

from azworxquant.v6 import gate_status


class GateStatusTests(unittest.TestCase):
    def test_exact_time_boundary_is_not_native_admission(self):
        instant = datetime(2026, 12, 10, 3, 8, 15, 108030, tzinfo=timezone.utc)
        self.assertEqual(gate_status.NATIVE_GATE_UTC, instant)
        expected_closed = {'gate': 'human-owner-approval', 'status': 'CLOSED',
                           'detail': 'no signed approval receipt supplied'}
        expected_native = {'gate': 'native-rc10-admission-evidence', 'status': 'CLOSED',
                           'detail': 'needs --native-evidence and --rc10-python'}
        for moment, status in ((instant - timedelta(microseconds=1), 'CLOSED'),
                               (instant, 'PASS'), (instant + timedelta(days=1), 'PASS')):
            with self.subTest(moment=moment):
                self.assertEqual(gate_status.unconfigured_gates(moment), [
                    expected_closed, {'gate': 'native-rc10-publication-age', 'status': status,
                                      'detail': 'opens 2026-12-10T03:08:15.108030+00:00 (2026-12-10T10:08:15.108030+07:00)'},
                    expected_native])

    def test_returned_rows_are_independent(self):
        first = gate_status.unconfigured_gates(gate_status.NATIVE_GATE_UTC)
        first[0]['status'] = 'fixture-mutated'
        first[2]['status'] = 'fixture-mutated'
        second = gate_status.unconfigured_gates(gate_status.NATIVE_GATE_UTC)
        self.assertEqual(second[0]['status'], 'CLOSED')
        self.assertEqual(second[2]['status'], 'CLOSED')
