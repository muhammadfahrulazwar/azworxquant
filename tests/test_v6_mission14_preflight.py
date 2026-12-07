"""Preflight: evidence generation round-trip and full pilot orchestration, synthetic/mocked inputs only."""
import base64
from datetime import timedelta
from hashlib import sha256
from importlib import metadata
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from azworxquant.v6 import admission
import tools.mission14_pilot as pilot
import tools.native_evidence as native


def _rh(data: bytes) -> str:
    return "sha256=" + base64.urlsafe_b64encode(sha256(data).digest()).rstrip(b"=").decode()


class EvidenceGenerationTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        site = self.root / "site"
        info = site / "nautilus_trader-2.0.0rc10.dist-info"
        info.mkdir(parents=True)
        (site / "m.py").write_bytes(b"module")
        (site / "core.so").write_bytes(b"binary")
        host = admission.host_target()
        plat = {"win": "win_amd64", "linux": "manylinux_2_17_" + host["machine"],
                "macosx": "macosx_11_0_" + host["machine"]}[host["family"]]
        tag = f"{host['python_tag']}-{host['abi_tag']}-{plat}"
        (info / "METADATA").write_text("Metadata-Version: 2.1\nName: nautilus_trader\nVersion: 2.0.0rc10\n")
        (info / "WHEEL").write_text(f"Wheel-Version: 1.0\nTag: {tag}\n")
        (info / "RECORD").write_text(f"m.py,{_rh(b'module')},6\ncore.so,{_rh(b'binary')},6\n"
                                     "nautilus_trader-2.0.0rc10.dist-info/RECORD,,\n")
        self.dist = metadata.PathDistribution(info)
        self.wheel = self.root / "x.whl"
        self.wheel.write_bytes(b"synthetic wheel")
        self.sbom = self.root / "sbom.json"
        self.sbom.write_text("{}")
        self.sec = self.root / "sec.json"
        self.sec.write_text(json.dumps({"osv_findings": 0, "unresolved_licenses": 0}))
        row = {"engine": "x", "net_pnl_usd": "1.00", "cash_usd": "2.00"}
        self.v1, self.rc = self.root / "v1.json", self.root / "rc.json"
        self.v1.write_text(json.dumps({"control": {**row, "engine": "v1"}}))
        self.rc.write_text(json.dumps({"control": {**row, "engine": "rc10"}}))

    def build(self, **over):
        args = dict(wheel=self.wheel, upstream_rev="a" * 40, sbom=self.sbom, security_report=self.sec,
                    reviewed_by="synthetic reviewer", reviewed_at="2026-12-10T05:00:00Z",
                    parity_v1=self.v1, parity_rc10=self.rc, distribution=self.dist)
        args.update(over)
        with patch.object(native, "pinned_wheel_hash", return_value=sha256(b"synthetic wheel").hexdigest()):
            return native.build(**args)

    def test_generated_evidence_is_admitted_only_when_pinned_and_after_deadline(self):
        evidence = self.build()
        path = self.root / "evidence.json"
        path.write_text(json.dumps(evidence, sort_keys=True))
        pin = self.root / "pin.json"
        after = admission.PUBLICATION_AGE_UTC + timedelta(seconds=1)
        kw = dict(now=after, pin_file=pin, distribution=self.dist)
        self.assertIn("reviewed evidence or repository pin missing or unreadable",
                      admission.verify_native_admission(path, **kw))
        pin.write_text(json.dumps({"evidence_sha256": sha256(path.read_bytes()).hexdigest()}))
        self.assertEqual(admission.verify_native_admission(path, **kw), [])
        self.assertIn("publication-age gate closed", admission.verify_native_admission(
            path, now=admission.PUBLICATION_AGE_UTC - timedelta(seconds=1), pin_file=pin, distribution=self.dist))

    def test_generator_refuses_bad_inputs_and_never_writes_a_pin(self):
        with self.assertRaisesRegex(ValueError, "pin"):
            native.build(wheel=self.wheel, upstream_rev="a" * 40, sbom=self.sbom, security_report=self.sec,
                         reviewed_by="r", reviewed_at="2026-12-10T05:00:00Z", parity_v1=self.v1,
                         parity_rc10=self.rc, distribution=self.dist)
        with self.assertRaisesRegex(ValueError, "reviewer"):
            self.build(reviewed_by=" ")
        with self.assertRaisesRegex(ValueError, "revision"):
            self.build(upstream_rev="abc")
        self.rc.write_text(json.dumps({"control": {"net_pnl_usd": "9.00", "cash_usd": "2.00"}}))
        with self.assertRaisesRegex(ValueError, "parity"):
            self.build()
        self.assertNotIn("PIN_FILE.write", Path(native.__file__).read_text(encoding="utf-8"))

    def test_real_requirements_pin_is_parsed(self):
        self.assertEqual(len(native.pinned_wheel_hash()), 64)


class PilotOrchestrationTests(unittest.TestCase):
    def test_full_run_sequence_with_mocked_subprocesses(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        normalized = root / "normalized"
        (normalized / "pilot").mkdir(parents=True)
        (normalized / "normalized.csv").write_text("x")
        manifest = {"provider": "p", "sha256": "s", "approved_by": None, "approval_sha256": None,
                    "instrument_spec_ref": None}
        (normalized / "pilot" / "MANIFEST_TEMPLATE.json").write_text(json.dumps(manifest))
        approval = root / "approval.json"
        approval.write_text(json.dumps({"approved_by": "synthetic-owner"}))
        calls = []

        def fake_run(command, **kwargs):
            calls.append([str(part) for part in command])
            joined = " ".join(map(str, command))
            if "tick_import" in joined:
                return str(root / "datasets" / "s") + "\n"
            if "azworxquant.v6.historical" in joined:
                scope = "hold" if "--holdout" in command else "dev"
                rows = [{"id": f"{scope}-{s}-{n}", "scenario": n, "strategy": s}
                        for s in ("S0", "S1", "S2") for n in ("baseline", "spread_x2")]
                return json.dumps(rows if scope == "dev" else rows[::2])
            return "forecast stored\n"

        passed = [{"gate": g, "status": "PASS", "detail": ""} for g in ("a", "b", "c")]
        args = pilot.argparse.Namespace(
            approval=approval, normalized_dir=normalized, workdir=root / "work", split="2026-11-02T14:30:00Z",
            instrument_spec_ref="synthetic-spec", rc10_python=Path("rc10py"), ai_python=Path("aipy"),
            chronos_src=Path("csrc"), chronos_model=Path("cmodel"), native_evidence=root / "ev.json")
        with patch.object(pilot, "gates", return_value=passed), patch.object(pilot, "_run", side_effect=fake_run):
            self.assertEqual(pilot.run(args), 0)
        modules = [c for c in calls if "-m" in c]
        self.assertEqual(len(calls), 1 + 2 + 3)  # import, dev + holdout, one baseline forecast per strategy
        self.assertIn("azworxquant.v6.tick_import", modules[0])
        self.assertTrue(all("--native-evidence" in c for c in calls[1:3]))
        self.assertIn("--holdout", calls[2])
        self.assertTrue(all("azworxquant.v6.prediction" in c and "--model" in c for c in calls[3:]))
        written = json.loads(next((root / "work").glob("pilot-summary-*.json")).read_text())
        self.assertEqual(len(written["development_runs"]), 6)
        self.assertEqual(len(written["predictions"]), 3)
        sent = json.loads((root / "work" / "manifest.json").read_text())
        self.assertEqual(sent["approved_by"], "synthetic-owner")
        self.assertEqual(sent["instrument_spec_ref"], "synthetic-spec")

    def test_any_single_closed_gate_blocks_everything(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for closed in range(3):
            state = [{"gate": str(i), "status": "CLOSED" if i == closed else "PASS", "detail": ""} for i in range(3)]
            args = pilot.argparse.Namespace(approval=None, workdir=root / f"w{closed}", native_evidence=None,
                                            rc10_python=None)
            with patch.object(pilot, "gates", return_value=state), patch.object(pilot, "_run") as runner:
                self.assertEqual(pilot.run(args), 2)
                runner.assert_not_called()
            self.assertFalse((root / f"w{closed}").exists())


if __name__ == "__main__":
    unittest.main()
