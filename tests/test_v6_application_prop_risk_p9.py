"""Property 9: accepted Risk_Limits round-trip through POST /api/trading/risk and load_risk.

Feature: application-completion, Property 9: Risk persistence round trip
Validates: Requirements 11.4

Persisted representation: ``_risk_to_json`` writes ``str(Decimal)`` and does not
normalize, so the on-disk string keeps the submitted form ("5.000" stays "5.000",
"1E+1" stays "1E+1"). The round trip is therefore exact both as Decimal values and
as ``str(Decimal(submitted))`` strings.
"""

from contextlib import ExitStack
from decimal import Decimal
from importlib.util import find_spec
import json
import os
from pathlib import Path
import tempfile
from time import sleep
import unittest

HAVE_DEPS = find_spec("hypothesis") is not None and find_spec("fastapi") is not None


def _missing_dependencies():
    if os.environ.get("AQ_REQUIRE_TERMINAL") == "1":
        raise AssertionError("pinned terminal dependencies (hypothesis, fastapi) required")
    raise unittest.SkipTest("optional hypothesis/fastapi dependencies unavailable")


def _trading(client, path, body=None):
    import urllib.error
    import urllib.request

    data = None if body is None else json.dumps(body).encode()
    headers = {} if data is None else {"Origin": client.origin, "X-AQ-Local": "1",
                                       "Content-Type": "application/json"}
    request = urllib.request.Request(client.origin + path, data=data, headers=headers,
                                     method="GET" if data is None else "POST")
    try:
        with client.opener.open(request, timeout=12) as response:
            return response.code, json.load(response)
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc)


def _retry(read, attempts=10):
    """Windows can briefly deny reads of a file just swapped in by os.replace."""
    for attempt in range(attempts):
        try:
            return read()
        except PermissionError:
            if attempt == attempts - 1:
                raise
            sleep(.05)


if HAVE_DEPS:
    from hypothesis import given, settings, strategies as st

    from azworxquant.v6.terminal_trading import RISK_CEILINGS, _load_settings, load_risk

    def _value(key: str):
        """A Decimal in (0, ceiling] rendered as one of several valid decimal strings."""
        ceiling = RISK_CEILINGS[key]
        min_places = max(0, -ceiling.adjusted())

        def scaled(places: int):
            top = int(ceiling.scaleb(places))
            return st.integers(min_value=1, max_value=top).map(lambda n: Decimal(n).scaleb(-places))

        def renderings(d: Decimal):
            padded = d.quantize(Decimal(1).scaleb(d.as_tuple().exponent - 3))
            return st.sampled_from([str(d), str(padded), format(d, "E"), str(d.normalize())])

        decimals = st.integers(min_value=min_places, max_value=min_places + 6).flatmap(scaled)
        return st.one_of(st.just(str(ceiling)), decimals.flatmap(renderings))

    def _assert_round_trip(case, expected: dict, client, settings_path: Path):
        """load_risk(_load_settings(file)), the file's strings and GET all equal ``expected``."""
        reloaded = _retry(lambda: load_risk(_load_settings(settings_path)))
        case.assertEqual(reloaded, expected)
        on_disk = _retry(lambda: json.loads(settings_path.read_text(encoding="utf-8")))["risk"]
        case.assertEqual(on_disk, {key: str(value) for key, value in expected.items()})
        status, payload = _trading(client, "/api/trading/risk")
        case.assertEqual(status, 200)
        case.assertEqual(payload["limits"], on_disk)
        case.assertIs(payload["allow_short"], False)

    LIMIT_MAPS = st.fixed_dictionaries({}, optional={key: _value(key) for key in RISK_CEILINGS}) \
        .filter(bool)

    class RiskProperty9Tests(unittest.TestCase):
        @classmethod
        def setUpClass(cls):
            from tests.test_v6_mission18 import Client, live

            cls._stack = ExitStack()
            try:
                root = Path(cls._stack.enter_context(tempfile.TemporaryDirectory()))
                origin, token = cls._stack.enter_context(live(root))
                cls.client = Client(origin)
                cls.client.login(token)
                cls.settings_path = root / "jobs" / "trading_settings.json"
            except BaseException:
                cls._stack.close()
                raise

        @classmethod
        def tearDownClass(cls):
            cls._stack.close()

        @settings(max_examples=200, deadline=None, derandomize=True, database=None)
        @given(submitted=LIMIT_MAPS)
        def test_accepted_limits_round_trip(self, submitted):
            """Feature: application-completion, Property 9: Risk persistence round trip.

            Validates: Requirements 11.4
            """
            status, before = _trading(self.client, "/api/trading/risk")
            self.assertEqual(status, 200)
            expected = {key: Decimal(value) for key, value in before["limits"].items()}
            expected.update({key: Decimal(value) for key, value in submitted.items()})

            status, payload = _trading(self.client, "/api/trading/risk", submitted)
            self.assertEqual(status, 200, (submitted, payload))
            self.assertEqual({key: Decimal(value) for key, value in payload["limits"].items()}, expected)
            for key, value in submitted.items():
                self.assertEqual(payload["limits"][key], str(Decimal(value)))
            self.assertTrue(all(expected[key] <= RISK_CEILINGS[key] for key in RISK_CEILINGS))
            _assert_round_trip(self, expected, self.client, self.settings_path)

    class RiskProperty9RestartTests(unittest.TestCase):
        def test_restart_reloads_last_persisted_limits(self):
            """Feature: application-completion, Property 9: Risk persistence round trip.

            Validates: Requirements 11.4
            """
            from tests.test_v6_mission18 import Client, live

            submitted = {"max_drawdown_pct": "1E+1", "max_position_pct": "5.000",
                         "max_aggregate_exposure_pct": "100.0", "stop_loss_pct": "0.0001",
                         "take_profit_pct": "0.02"}
            expected = {key: Decimal(value) for key, value in submitted.items()}
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                settings_path = root / "jobs" / "trading_settings.json"
                with live(root) as (origin, token):
                    client = Client(origin)
                    client.login(token)
                    self.assertEqual(_trading(client, "/api/trading/risk", submitted)[0], 200)
                with live(root) as (origin, token):
                    client = Client(origin)
                    client.login(token)
                    status, payload = _trading(client, "/api/trading/risk")
                    self.assertEqual(status, 200)
                    self.assertEqual(payload["limits"], submitted)
                    _assert_round_trip(self, expected, client, settings_path)
else:
    class RiskProperty9Tests(unittest.TestCase):
        def test_accepted_limits_round_trip(self):
            _missing_dependencies()


if __name__ == "__main__":
    unittest.main()
