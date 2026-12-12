"""V6.3 finding 1.3: engine identity must fail closed even under -O."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from azworxquant.v6 import runtime, strategy_lab as lab


class ManifestEngineIntegrityTests(unittest.TestCase):
    def check_identity(self, engine, error, message, trials):
        start = datetime(2020, 1, 1, tzinfo=timezone.utc)
        tick = SimpleNamespace(source_sha256="synthetic-test-only")
        sessions = tuple(SimpleNamespace(id=str(i), ticks=(tick,),
                         start=start + timedelta(days=i), end=start + timedelta(days=i))
                         for i in range(2))
        recipe = {"sealed_holdout": {"start_utc": (start + timedelta(days=2)).isoformat()}}
        config = SimpleNamespace(wall_seconds=10, max_runs=2, features=(),
                                 variations=({"lookback": 3, "dip_cents": 20},))
        before_trial = Mock(side_effect=[None, RuntimeError("second trial reached")])
        outcome = {"feature_seconds": 0, "metrics": {"net_pnl_usd": "0"}}
        with patch.object(lab, "fixture", return_value=(recipe, sessions)), \
                patch.object(lab, "experiment_manifest", return_value={"engine": "expected"}), \
                patch.object(runtime, "_run_reference_slice", return_value=(engine, outcome)) as replay:
            with self.assertRaisesRegex(error, message):
                lab.build_experiment(config, before_trial=before_trial)
            self.assertEqual(replay.call_count, 1)
            self.assertEqual(before_trial.call_count, trials)
        if trials == 1:
            self.assertIn("feature_seconds", outcome)

    def test_mismatch_is_rejected(self):
        self.check_identity("unexpected", ValueError, "engine manifest mismatch", 1)

    def test_matching_identity_continues(self):
        self.check_identity("expected", RuntimeError, "second trial reached", 2)

    def test_optimized_interpreter(self):
        root = Path(__file__).resolve().parents[1]
        script = ("import sys, unittest; sys.path.insert(0, 'tests'); "
                  "from test_v6_manifest_engine_integrity import ManifestEngineIntegrityTests as T; "
                  "suite=unittest.TestSuite([T('test_mismatch_is_rejected'), "
                  "T('test_matching_identity_continues')]); "
                  "sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())")
        result = subprocess.run([sys.executable, "-E", "-O", "-c", script], cwd=root,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
