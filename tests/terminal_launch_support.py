"""Sanitized readiness checks for local subprocess test launchers."""
import re
from pathlib import Path
from subprocess import Popen
from time import monotonic, sleep


def _category(output: str) -> str:
    lower = output.lower()
    if 'address already in use' in lower or 'winerror 10048' in lower:
        return 'bind_failed'
    if 'application startup failed' in lower:
        return 'startup_failed'
    if 'invalid terminal roots, configuration' in lower:
        return 'configuration_rejected'
    if 'traceback (most recent call last)' in lower:
        return 'exception_reported'
    return 'no_classified_error'


def wait_for_launch(process: Popen, log: Path, port: int, *, timeout: float = 15) -> str:
    """Return the token only to the caller; never include log text in diagnostics."""
    pattern = re.compile(rf'http://127\.0\.0\.1:{port}/#([A-Za-z0-9_-]+)')
    deadline = monotonic() + timeout
    while True:
        output = log.read_text(encoding='utf-8', errors='replace')
        status = process.poll()
        if status is not None:
            raise AssertionError(f'terminal exited before readiness; exit={status}; category={_category(output)}')
        token = pattern.search(output)
        if token is not None:
            return token.group(1)
        if monotonic() >= deadline:
            raise AssertionError(f'terminal condition timed out; process=running; category={_category(output)}')
        sleep(.06)
