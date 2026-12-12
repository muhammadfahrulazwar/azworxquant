"""Legacy CLI and package status agree for the no-input path."""
from datetime import timedelta
import unittest

from azworxquant.v6 import gate_status
from tools import mission14_pilot


class GateStatusCompatibilityTests(unittest.TestCase):
    def test_legacy_no_input_rows_match_package(self):
        instant = gate_status.NATIVE_GATE_UTC
        for moment in (instant - timedelta(microseconds=1), instant, instant + timedelta(days=1)):
            with self.subTest(moment=moment):
                self.assertEqual(mission14_pilot.gates(None, now=moment),
                                 gate_status.unconfigured_gates(moment))
