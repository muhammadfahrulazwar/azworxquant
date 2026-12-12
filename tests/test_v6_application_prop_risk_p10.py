"""Property 10: startup clamps arbitrary persisted Risk_Limits to within ceilings.

Feature: application-completion, Property 10: Startup clamps persisted limits
Validates: Requirements 11.5
"""

from decimal import Decimal, InvalidOperation
from importlib.util import find_spec
import json
import os
from pathlib import Path
import tempfile
import unittest

HAVE_DEPS = find_spec("hypothesis") is not None and find_spec("fastapi") is not None


def _missing_dependencies():
    if os.environ.get("AQ_REQUIRE_TERMINAL") == "1":
        raise AssertionError("pinned terminal dependencies (hypothesis, fastapi) required")
    raise unittest.SkipTest("optional hypothesis/fastapi dependencies unavailable")


if HAVE_DEPS:
    from hypothesis import given, settings, strategies as st

    from azworxquant.v6.terminal_trading import RISK_CEILINGS, _load_settings, load_risk

    # Shipped ceilings, restated so a silently raised ceiling also fails this test.
    SHIPPED = {
        "max_drawdown_pct": Decimal("15.0"),
        "max_position_pct": Decimal("25.0"),
        "max_aggregate_exposure_pct": Decimal("100.0"),
        "stop_loss_pct": Decimal("0.015"),
        "take_profit_pct": Decimal("0.03"),
    }

    def oracle_value(value, ceiling: Decimal) -> Decimal:
        """Independent per-key model of Requirement 11.5."""
        if isinstance(value, bool) or not isinstance(value, (str, int, float, Decimal)):
            return ceiling
        try:
            parsed = Decimal(str(value)) if isinstance(value, float) else Decimal(value)
        except (InvalidOperation, ValueError, TypeError):
            return ceiling
        if not parsed.is_finite():
            return ceiling
        return parsed if Decimal(0) < parsed <= ceiling else ceiling

    def oracle(settings_obj) -> dict:
        stored = settings_obj.get("risk") if isinstance(settings_obj, dict) else None
        if not isinstance(stored, dict):
            stored = {}
        return {key: oracle_value(stored.get(key), c) for key, c in SHIPPED.items()}

    SPECIAL_STRINGS = st.sampled_from([
        "0", "-0", "0.0", "-1", "-0.001", "NaN", "nan", "-NaN", "sNaN", "Infinity", "-Infinity",
        "inf", "1e999999999", "1E-999999", " 1 ", "1_0", "0x1", "1,5", "", " ", "abc", "1e", "--1",
        "\u0661", "\uff11", "\u0661\u0662", "\u0660.\u0665", "0." + "0" * 500 + "1", "9" * 600,
        "１.５", "15.0000000000000000000001", "0.0150", "100", "25.00",
    ])
    JSON_SCALARS = st.one_of(
        st.none(), st.booleans(), st.integers(), st.floats(), st.text(max_size=20),
    )
    JUNK = st.recursive(
        JSON_SCALARS,
        lambda inner: st.one_of(st.lists(inner, max_size=3),
                                st.dictionaries(st.text(max_size=5), inner, max_size=3)),
        max_leaves=6,
    )

    def limit_value(ceiling: Decimal, *, json_safe: bool):
        in_range = st.decimals(min_value=Decimal(0), max_value=ceiling,
                               allow_nan=False, allow_infinity=False)
        above = st.decimals(min_value=ceiling, max_value=ceiling * 1000,
                            allow_nan=False, allow_infinity=False)
        decimal_like = st.one_of(in_range, above, st.decimals())
        options = [
            decimal_like.map(str),
            st.just(str(ceiling)),
            st.integers(min_value=-5, max_value=int(ceiling) + 5),
            st.integers(),
            st.floats(),
            st.floats(min_value=0.0, max_value=float(ceiling) * 2),
            SPECIAL_STRINGS,
            st.text(max_size=30),
            st.text(alphabet="0123456789.-+eE", max_size=12),
            JUNK,
        ]
        if not json_safe:
            options.append(decimal_like)
        return st.one_of(*options)

    def risk_object(*, json_safe: bool):
        known = st.fixed_dictionaries(
            {}, optional={key: limit_value(c, json_safe=json_safe) for key, c in SHIPPED.items()}
        )
        extra = st.dictionaries(st.text(max_size=12).filter(lambda k: k not in SHIPPED), JUNK, max_size=3)
        return st.builds(lambda a, b: {**b, **a}, known, extra)

    def settings_object(*, json_safe: bool):
        risk_choice = st.one_of(
            st.none(),  # sentinel: "risk" key absent
            st.just("null"),
            st.lists(JSON_SCALARS, max_size=3),
            st.text(max_size=10),
            st.integers(),
            risk_object(json_safe=json_safe),
            risk_object(json_safe=json_safe),
        )
        legacy = st.one_of(st.none(), limit_value(SHIPPED["max_drawdown_pct"], json_safe=json_safe))

        def build(risk, legacy_value, extras):
            blob = dict(extras)
            if legacy_value is not None:
                blob["max_drawdown_pct"] = legacy_value  # legacy top-level: must be ignored
            if risk == "null":
                blob["risk"] = None
            elif risk is not None:
                blob["risk"] = risk
            return blob

        extras = st.dictionaries(
            st.sampled_from(["ccxt_exchange", "starting_balance", "unknown", "ai_combo", "x"]),
            JUNK, max_size=3,
        )
        return st.builds(build, risk_choice, legacy, extras)

    FILE_BYTES = st.one_of(
        settings_object(json_safe=True).map(lambda o: json.dumps(o).encode("utf-8")),
        settings_object(json_safe=True).map(lambda o: json.dumps(o, indent=2).encode("utf-8")),
        JUNK.map(lambda o: json.dumps(o).encode("utf-8")),  # often non-object JSON
        st.text(max_size=60).map(lambda t: t.encode("utf-8", "surrogatepass")),
        st.binary(max_size=60),
        settings_object(json_safe=True).map(lambda o: json.dumps(o).encode("utf-8")[:-1]),  # truncated
    )

    class RiskProperty10Tests(unittest.TestCase):
        def assert_clamped(self, result, expected):
            self.assertEqual(set(result), set(SHIPPED))
            self.assertEqual(set(RISK_CEILINGS), set(SHIPPED))
            for key, ceiling in SHIPPED.items():
                value = result[key]
                self.assertIsInstance(value, Decimal, key)
                self.assertTrue(value.is_finite(), key)
                self.assertTrue(Decimal(0) < value <= ceiling, (key, value))
                self.assertEqual(RISK_CEILINGS[key], ceiling, key)
                self.assertEqual(value, expected[key], key)

        @settings(max_examples=200, deadline=None, derandomize=True, database=None)
        @given(blob=settings_object(json_safe=False))
        def test_load_risk_clamps_arbitrary_settings(self, blob):
            """Feature: application-completion, Property 10: Startup clamps persisted limits.

            Validates: Requirements 11.5
            """
            self.assert_clamped(load_risk(blob), oracle(blob))

        @settings(max_examples=200, deadline=None, derandomize=True, database=None)
        @given(data=FILE_BYTES)
        def test_load_risk_from_settings_file_clamps(self, data):
            """Feature: application-completion, Property 10: Startup clamps persisted limits.

            Validates: Requirements 11.5
            """
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "trading_settings.json"
                path.write_bytes(data)
                try:
                    parsed = json.loads(path.read_text(encoding="utf-8"))
                except (UnicodeDecodeError, ValueError):
                    parsed = None  # invalid JSON / encoding: every limit falls back to its ceiling
                expected = oracle(parsed)
                self.assert_clamped(load_risk(_load_settings(path)), expected)
else:
    class RiskProperty10Tests(unittest.TestCase):
        def test_load_risk_clamps_arbitrary_settings(self):
            _missing_dependencies()

        def test_load_risk_from_settings_file_clamps(self):
            _missing_dependencies()


if __name__ == "__main__":
    unittest.main()
