"""V6.3 V62-04: explicit engine selection must never silently fall back."""
import unittest
from unittest.mock import patch

from azworxquant.v6 import runtime


class EngineSelectionTests(unittest.TestCase):
    def test_explicit_unsupported_strategy_does_not_enter_reference(self):
        with patch("importlib.util.find_spec", return_value=object()), \
                patch.object(runtime, "Decimal", side_effect=AssertionError("reference simulator reached")):
            with self.assertRaisesRegex(ValueError, "unsupported strategy for explicit nautilus engine"):
                runtime._run_reference_slice((), [], "S2", engine_mode="nautilus")

    def test_explicit_missing_engine_still_fails_closed(self):
        with patch("importlib.util.find_spec", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "not installed"):
                runtime._run_reference_slice((), [], "S0", engine_mode="nautilus")

    def test_lab_profile_does_not_accept_native_engine(self):
        with patch("importlib.util.find_spec", side_effect=AssertionError("optional discovery reached")):
            with self.assertRaisesRegex(ValueError, "requires the standard-library reference"):
                runtime._run_reference_slice((), [], "S2", engine_mode="nautilus", lab_profile={})
