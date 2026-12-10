"""Finding 1.2: fixed synthetic policy schema, without new configurability."""
from dataclasses import asdict, fields
from inspect import signature
import unittest

from azworxquant.v6.scalping import RiskPolicy
from azworxquant.v6 import strategy_lab


class RiskPolicySchemaTests(unittest.TestCase):
    def test_fixed_entry_cap_is_a_serialized_field(self):
        field = next(f for f in fields(RiskPolicy) if f.name == "max_entries")
        self.assertFalse(field.init)
        self.assertEqual(RiskPolicy.max_entries, 4)
        self.assertEqual(asdict(RiskPolicy())["max_entries"], 4)

    def test_no_new_constructor_parameter(self):
        self.assertEqual(tuple(signature(RiskPolicy).parameters), (
            "kill_switch", "halted", "peak", "max_spread", "max_notional",
            "max_loss", "max_drawdown", "max_trade_risk", "quantity", "fee", "slippage",
        ))
        with self.assertRaises(TypeError):
            RiskPolicy(max_entries=4)

    def test_legacy_default_policy_digest_is_unchanged(self):
        recipe, sessions = strategy_lab.fixture()
        config = strategy_lab.configuration(strategy_lab.DEFAULT_CONFIG)
        manifest = strategy_lab.experiment_manifest(config, recipe, sessions)
        self.assertEqual(manifest["schema"], 1)
        self.assertEqual(manifest["risk_policy"]["max_entries"], 4)
        self.assertEqual(manifest["risk_policy_sha256"],
                         "8022b57ef5f48e0034fcc7aec2386a04ac853139196cccc3ebba209cfba17bae")
