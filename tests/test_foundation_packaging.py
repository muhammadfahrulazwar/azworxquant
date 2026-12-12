"""Offline foundation CLI resource and metadata compatibility."""
from importlib.resources import files
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class FoundationPackagingTests(unittest.TestCase):
    def test_bundled_default_matches_checkout_config(self):
        self.assertEqual(files("azworxquant").joinpath("paper.toml").read_bytes(),
                         (ROOT / "configs/paper.toml").read_bytes())

    def test_outside_checkout_cli_and_fail_closed_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp)
            env = {**os.environ, "PYTHONPATH": str(ROOT), "AQ_MODE": "paper"}

            def doctor(*args, mode="paper"):
                return subprocess.run([sys.executable, "-m", "azworxquant", *args, "doctor"],
                                      cwd=cwd, env={**env, "AQ_MODE": mode},
                                      capture_output=True, text=True, timeout=30)

            result = doctor()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["network"], "offline")
            self.assertEqual(doctor(mode="live").returncode, 2)
            self.assertEqual(doctor("--config", "missing.toml").returncode, 2)
            (cwd / "configs").mkdir()
            self.assertEqual(doctor().returncode, 2)
            config = cwd / "configs" / "paper.toml"
            config.write_text('mode = "live"\n', encoding="utf-8")
            self.assertEqual(doctor().returncode, 2)
            config.write_bytes((ROOT / "configs/paper.toml").read_bytes())
            self.assertEqual(doctor().returncode, 0)
