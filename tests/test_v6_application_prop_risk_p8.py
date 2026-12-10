"""Property 8: Risk_Limits never exceed their shipped ceilings.

Feature: application-completion, Property 8: Risk limits never exceed ceilings
Validates: Requirements 11.3

Part A drives the pure ``clamp_risk`` validator with tagged inputs whose expected
outcome is fixed at generation time (an oracle independent of ``_parse_limit``).
Part B drives sequenced ``POST /api/trading/risk`` submissions against one live
terminal and checks the applied limits (``GET /api/trading/risk`` reads the mounted
engine/runner configs) against a model after every submission.
"""

from contextlib import ExitStack
from decimal import Decimal, localcontext
from importlib.util import find_spec
import json
import math
import os
from pathlib import Path
import tempfile
import unittest

HAVE_DEPS = (find_spec("hypothesis") is not None and find_spec("fastapi") is not None
             and find_spec("uvicorn") is not None)

ERROR = "risk_limit_out_of_bounds"
UNKNOWN_KEYS = ("allow_short", "fee_bps", "slippage_bps", "MAX_DRAWDOWN_PCT", "max_drawdown", "")
NON_FINITE = ("NaN", "nan", "-NaN", "sNaN", "Infinity", "-Infinity", "inf", "-inf")
JUNK = ("", " ", "abc", "1e", "--1", "0x10", "1,5", "1.2.3", "ten", "%", "null", "true", "1/2")


def _missing_dependencies():
    if os.environ.get("AQ_REQUIRE_TERMINAL") == "1":
        raise AssertionError("pinned terminal dependencies (hypothesis, fastapi, uvicorn) required")
    raise unittest.SkipTest("optional hypothesis/fastapi dependencies unavailable")


if HAVE_DEPS:
    from hypothesis import given, settings, strategies as st

    from azworxquant.v6 import terminal_trading

    CEILINGS = dict(terminal_trading.RISK_CEILINGS)
    KEYS = tuple(sorted(CEILINGS))
    TINY = (Decimal("1E-30"), Decimal("1E-12"), Decimal("0.0001"), Decimal("1"))

    # Each strategy yields (raw, expected) where expected is the accepted Decimal or
    # None when the entry must be rejected.
    def valid_strings(ceiling: Decimal):
        inside = st.decimals(min_value=Decimal("1E-8"), max_value=ceiling, places=8,
                             allow_nan=False, allow_infinity=False).filter(lambda d: d > 0)
        exact = st.sampled_from([str(ceiling), format(ceiling.normalize(), "f"),
                                 format(ceiling, "E"), f"{ceiling}000"])
        return st.one_of(
            inside.map(lambda d: (str(d), d)),
            exact.map(lambda s: (s, Decimal(s))),
        )

    def invalid_strings(ceiling: Decimal):
        # Exact addition: the default 28-digit context would round ceiling + 1E-30 back to ceiling.
        with localcontext() as ctx:
            ctx.prec = 100
            above_values = sorted({str(ceiling + t) for t in TINY})
        above = st.sampled_from(above_values)
        negative = st.decimals(min_value=Decimal("-1000"), max_value=Decimal("-1E-8"), places=8,
                               allow_nan=False, allow_infinity=False).map(str)
        zeros = st.sampled_from(["0", "0.0", "-0", "0E-10", "+0"])
        return st.one_of(above, negative, zeros, st.sampled_from(NON_FINITE), st.sampled_from(JUNK)) \
            .map(lambda s: (s, None))

    def non_strings(ceiling: Decimal):
        def classify_int(i):
            return (i, Decimal(i) if 0 < i <= ceiling else None)

        def classify_float(f):
            if not math.isfinite(f) or f <= 0:
                return (f, None)
            d = Decimal(repr(f))
            return (f, d if d <= ceiling else None)

        return st.one_of(
            st.integers(min_value=-5, max_value=150).map(classify_int),
            st.floats(allow_nan=True, allow_infinity=True, width=64).map(classify_float),
            st.floats(min_value=1e-6, max_value=float(ceiling)).map(classify_float),
            st.sampled_from([True, False, None]).map(lambda v: (v, None)),
            st.sampled_from([["10"], {"v": "1"}, ()]).map(lambda v: (v, None)),
        )

    def entry(key: str, *, strings_only: bool):
        ceiling = CEILINGS[key]
        # Valid entries are weighted up: one invalid entry rejects the whole map, so an
        # even mix would leave the accept path rarely exercised.
        kinds = ["valid"] * 4 + ["invalid"] + ([] if strings_only else ["non-string"] * 2)
        by_kind = {"valid": valid_strings(ceiling), "invalid": invalid_strings(ceiling),
                   "non-string": non_strings(ceiling)}
        return st.sampled_from(kinds).flatmap(by_kind.__getitem__) \
            .map(lambda pair: (key, pair[0], pair[1]))

    def unknown_entry(*, strings_only: bool):
        value = st.sampled_from(["1", "0.01", "true"]) if strings_only else \
            st.sampled_from(["1", "0.01", 1, True, None])
        return st.tuples(st.sampled_from(UNKNOWN_KEYS), value).map(lambda kv: (kv[0], kv[1], None))

    @st.composite
    def submissions(draw, *, strings_only: bool):
        """A submitted map plus the oracle verdict for each of its entries."""
        known = draw(st.lists(st.sampled_from(KEYS), unique=True, max_size=len(KEYS)))
        entries = [draw(entry(key, strings_only=strings_only)) for key in known]
        if draw(st.integers(0, 4)) == 0:
            entries.append(draw(unknown_entry(strings_only=strings_only)))
        raw = {key: value for key, value, _ in entries}
        expected = {key: exp for key, _, exp in entries}
        return raw, expected

    @st.composite
    def valid_current(draw):
        return {key: draw(st.one_of(
            st.just(CEILINGS[key]),
            st.decimals(min_value=Decimal("1E-6"), max_value=CEILINGS[key], places=6,
                        allow_nan=False, allow_infinity=False).filter(lambda d: d > 0),
        )) for key in KEYS}

    def assert_within_ceilings(test, limits):
        test.assertEqual(set(limits), set(KEYS))
        for key, value in limits.items():
            test.assertTrue(value.is_finite(), (key, value))
            test.assertGreater(value, 0, key)
            test.assertLessEqual(value, CEILINGS[key], key)

    class RiskClampProperty8Tests(unittest.TestCase):
        @settings(max_examples=200, deadline=None, derandomize=True, database=None)
        @given(submission=submissions(strings_only=False), current=valid_current())
        def test_clamp_risk_never_exceeds_ceilings(self, submission, current):
            """Feature: application-completion, Property 8: Risk limits never exceed ceilings.

            Validates: Requirements 11.3
            """
            raw, expected = submission
            current_before = dict(current)
            should_accept = all(value is not None for value in expected.values())
            try:
                result = terminal_trading.clamp_risk(raw, current)
            except ValueError as exc:
                self.assertEqual(str(exc), ERROR)
                self.assertFalse(should_accept, f"false rejection of {raw!r}")
            else:
                self.assertTrue(should_accept, f"accepted invalid submission {raw!r}")
                assert_within_ceilings(self, result)
                for key in KEYS:
                    want = expected[key] if key in expected else current[key]
                    self.assertEqual(result[key], want, key)
            self.assertEqual(current, current_before)  # input not mutated

    def _request(client, path, body=None):
        import urllib.error
        import urllib.request

        data = None if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode())
        headers = {} if data is None else {"Origin": client.origin, "X-AQ-Local": "1",
                                           "Content-Type": "application/json"}
        request = urllib.request.Request(client.origin + path, data=data, headers=headers,
                                         method="GET" if data is None else "POST")
        try:
            with client.opener.open(request, timeout=12) as response:
                return response.code, json.load(response)
        except urllib.error.HTTPError as exc:
            return exc.code, json.load(exc)

    @st.composite
    def post_bodies(draw):
        """(body, expected entries or None when the shape alone forces rejection)."""
        choice = draw(st.integers(0, 9))
        if choice == 0:
            return draw(st.sampled_from([[], ["max_drawdown_pct"], "10", 5, b"null", b"not json", b"{"])), None
        if choice == 1:
            return {}, None
        raw, expected = draw(submissions(strings_only=True))
        if choice == 2 and raw:  # a non-string value always fails the endpoint shape check
            key = draw(st.sampled_from(sorted(raw)))
            raw[key] = draw(st.sampled_from([5, 0.01, True, None, ["1"]]))
            return raw, None
        return raw, (expected if raw else None)

    class RiskEndpointProperty8Tests(unittest.TestCase):
        @classmethod
        def setUpClass(cls):
            from tests.test_v6_mission18 import Client, live

            cls._stack = ExitStack()
            try:
                root = Path(cls._stack.enter_context(tempfile.TemporaryDirectory()))
                origin, token = cls._stack.enter_context(live(root))
                cls.client = Client(origin)
                cls.client.login(token)
            except BaseException:
                cls._stack.close()
                raise

        @classmethod
        def tearDownClass(cls):
            cls._stack.close()

        def _limits(self):
            status, payload = _request(self.client, "/api/trading/risk")
            self.assertEqual(status, 200)
            self.assertIs(payload["allow_short"], False)
            self.assertEqual({k: Decimal(v) for k, v in payload["ceilings"].items()}, CEILINGS)
            return {key: Decimal(value) for key, value in payload["limits"].items()}

        @settings(max_examples=200, deadline=None, derandomize=True, database=None)
        @given(sequence=st.lists(post_bodies(), min_size=1, max_size=6))
        def test_sequenced_posts_never_exceed_ceilings(self, sequence):
            """Feature: application-completion, Property 8: Risk limits never exceed ceilings.

            Validates: Requirements 11.3
            """
            reset = {key: str(value) for key, value in CEILINGS.items()}
            status, _ = _request(self.client, "/api/trading/risk", reset)
            self.assertEqual(status, 200)
            model = dict(CEILINGS)
            self.assertEqual(self._limits(), model)
            for body, expected in sequence:
                should_accept = expected is not None and all(v is not None for v in expected.values())
                status, payload = _request(self.client, "/api/trading/risk", body)
                if should_accept:
                    self.assertEqual(status, 200, (body, payload))
                    model.update(expected)
                else:
                    self.assertEqual((status, payload), (400, {"error": ERROR}), body)
                applied = self._limits()
                assert_within_ceilings(self, applied)
                self.assertEqual(applied, model, body)
else:
    class RiskClampProperty8Tests(unittest.TestCase):
        def test_clamp_risk_never_exceeds_ceilings(self):
            _missing_dependencies()

    class RiskEndpointProperty8Tests(unittest.TestCase):
        def test_sequenced_posts_never_exceed_ceilings(self):
            _missing_dependencies()


if __name__ == "__main__":
    unittest.main()
