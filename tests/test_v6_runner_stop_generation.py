"""V62-02 / CR-02: deterministic stop interleavings with an in-memory mock."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import unittest
from unittest.mock import Mock

from azworxquant.v6.autonomous_runner import AutonomousStrategyRunner


class RunnerStopGenerationTests(unittest.TestCase):
    def setUp(self):
        self.latched = False
        self.engine = Mock()
        self.engine.get_summary.side_effect = lambda: {"emergency_stopped": self.latched}
        self.engine.check_protective_exits.return_value = []
        self.engine.emergency_stop.side_effect = self.latch
        self.quote = {"price": "1.00", "source": "synthetic-fixture"}

    def latch(self):
        self.latched = True
        return {"emergency_stopped": True}

    def activate_stop(self, runner):
        # Characterize the original terminal route as well as the new boundary.
        stop = getattr(runner, "emergency_stop", None)
        if stop is not None:
            return stop()
        summary = self.engine.emergency_stop()
        runner.stop()
        return summary

    def test_stop_before_slow_observation_prevents_all_execution_mutations(self):
        entered, release = Event(), Event()

        def observe(_):
            entered.set()
            if not release.wait(10):
                raise TimeoutError("fixture release")
            return self.quote

        runner = AutonomousStrategyRunner(self.engine, observe)
        try:
            runner.start()
            self.assertTrue(entered.wait(10))
            summary = self.activate_stop(runner)
            self.assertTrue(summary["emergency_stopped"])
            status = runner.status()
            start_status = runner.start()
        finally:
            release.set()
            runner.stop()
        self.engine.mark_to_market.assert_not_called()
        self.engine.check_protective_exits.assert_not_called()
        self.engine.submit_signal.assert_not_called()
        self.assertEqual(status["state"], "stopping")
        self.assertTrue(status["stop_requested"])
        self.assertFalse(status["termination_confirmed"])
        self.assertEqual(start_status["state"], "stopping")
        self.assertEqual(runner.status()["state"], "stopped")
        self.assertTrue(runner.status()["termination_confirmed"])

    def test_delayed_advisor_is_a_cancelled_audit_not_execution(self):
        entered, release = Event(), Event()

        def advisor(_):
            entered.set()
            if not release.wait(10):
                raise TimeoutError("fixture release")
            return {"status": "ok", "proposal": {"decision": "HOLD"},
                    "decision_source": "external-mock"}

        runner = AutonomousStrategyRunner(self.engine, lambda _: self.quote)
        with ThreadPoolExecutor(1) as pool:
            pending = pool.submit(runner.step_once, advisor=advisor)
            try:
                self.assertTrue(entered.wait(10))
                self.activate_stop(runner)
                pending_status = runner.status()
                # Even an independently cleared mock latch cannot authorize stale work.
                self.latched = False
            finally:
                release.set()
            result = pending.result(timeout=10)
        self.assertEqual(result["execution"], {"status": "blocked", "reason": "runner_stopped"})
        self.assertFalse(pending_status["termination_confirmed"])
        self.assertEqual(pending_status["state"], "stopping")
        self.engine.mark_to_market.assert_called_once()
        self.engine.check_protective_exits.assert_called_once()
        self.engine.submit_signal.assert_not_called()
        self.assertEqual(self.engine.record_ai_step.call_args.args[1], result)
        self.assertEqual(runner.status()["ticks_processed"], 0)
        self.assertTrue(runner.status()["termination_confirmed"])

    def test_existing_latch_blocks_fresh_step_without_observation(self):
        provider = Mock(return_value=self.quote)
        runner = AutonomousStrategyRunner(self.engine, provider)
        self.latched = True
        self.assertEqual(runner.step_once()["execution"]["status"], "blocked")
        provider.assert_not_called()
        self.engine.mark_to_market.assert_not_called()
