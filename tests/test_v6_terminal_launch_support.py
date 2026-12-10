"""Launcher diagnostics use synthetic logs, never real bootstrap credentials."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import terminal_launch_support as support
else:
    import terminal_launch_support as support


class LaunchSupportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.log = Path(tmp.name) / 'server.log'
        self.process = Mock()
        self.process.poll.return_value = None

    def test_exited_process_fails_immediately_without_log_disclosure(self):
        self.process.poll.return_value = 1
        self.log.write_text('Traceback (most recent call last)\nfixture-private-text', encoding='utf-8')
        with patch.object(support, 'sleep') as pause:
            with self.assertRaisesRegex(AssertionError, '^terminal exited before readiness; exit=1; category=exception_reported$') as error:
                support.wait_for_launch(self.process, self.log, 8765)
            pause.assert_not_called()
        self.assertNotIn('fixture-private-text', str(error.exception))

    def test_readiness_is_bound_to_expected_port(self):
        self.log.write_text('http://127.0.0.1:8766/#fixture-other\nhttp://127.0.0.1:8765/#fixture-correct', encoding='utf-8')
        self.assertEqual(support.wait_for_launch(self.process, self.log, 8765), 'fixture-correct')

    def test_timeout_reports_only_category(self):
        self.log.write_text('WinError 10048 fixture-private-text', encoding='utf-8')
        with self.assertRaisesRegex(AssertionError, '^terminal condition timed out; process=running; category=bind_failed$') as error:
            support.wait_for_launch(self.process, self.log, 8765, timeout=0)
        self.assertNotIn('fixture-private-text', str(error.exception))

    def test_dead_process_cannot_claim_ready(self):
        self.process.poll.return_value = 0
        self.log.write_text('http://127.0.0.1:8765/#fixture-private-text', encoding='utf-8')
        with self.assertRaisesRegex(AssertionError, '^terminal exited before readiness; exit=0; category=no_classified_error$'):
            support.wait_for_launch(self.process, self.log, 8765)


class JobHTTPEventTests(unittest.TestCase):
    def test_only_fixed_route_labels_and_statuses_are_returned(self):
        origin = 'http://127.0.0.1:8765'
        job = origin + '/api/v1/jobs/' + 'a' * 32 + '?fixture=private-fixture#private-fixture'
        self.assertEqual(support.job_http_event(job, origin, 'GET', 409), 'poll:409')
        self.assertEqual(support.job_http_event(job, origin, 'GET', None), 'poll:transport_failed')
        self.assertEqual(support.job_http_event(origin + '/api/v1/strategy-lab/jobs', origin, 'POST', 202), 'submit:202')

    def test_other_routes_and_invalid_statuses_are_ignored(self):
        origin = 'http://127.0.0.1:8765'
        job = origin + '/api/v1/jobs/' + 'a' * 32
        for url, method, status in ((job, 'GET', 999), (job, 'POST', 200),
                                    (origin + '/api/v1/session', 'POST', 200),
                                    (job.replace('8765', '8766'), 'GET', 200),
                                    ('http://[fixture', 'GET', 200),
                                    (origin + '/api/v1/jobs/private-fixture', 'GET', 200)):
            with self.subTest(method=method, status=status):
                self.assertIsNone(support.job_http_event(url, origin, method, status))
