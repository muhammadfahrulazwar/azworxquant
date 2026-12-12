"""Temporary trace harness for the original Mission 22B local HTTP test."""
import asyncio
from collections import Counter
import faulthandler
import json
from pathlib import Path
import sqlite3
import sys
from threading import Timer, current_thread
from time import monotonic
import unittest
from urllib.request import OpenerDirector, Request
from functools import wraps
from unittest.mock import patch

from azworxquant.v6 import terminal, terminal_broker, terminal_jobs, terminal_orchestrator


def record(kind, **fields):
    print(json.dumps({"kind": kind, **fields}, sort_keys=True), flush=True)


def details(start):
    return {"seconds": round(monotonic() - start, 3), "thread": current_thread().name}


class ObservedConnection(sqlite3.Connection):
    def execute(self, sql, *args, **kwargs):
        start = monotonic()
        try:
            return super().execute(sql, *args, **kwargs)
        finally:
            if monotonic() - start >= 0.15:
                record("sqlite_execute", database=self.diagnostic_name, operation=sql.split()[0], **details(start))

    def __exit__(self, *args):
        start = monotonic()
        try:
            return super().__exit__(*args)
        finally:
            if monotonic() - start >= 0.15:
                record("sqlite_transaction_exit", database=self.diagnostic_name, **details(start))


def observed_connect(database, *args, **kwargs):
    kwargs.setdefault("factory", ObservedConnection)
    connection = connect(database, *args, **kwargs)
    connection.diagnostic_name = Path(str(database).split("?")[0]).name
    return connection


def app_factory(*args, **kwargs):
    app = create_app(*args, **kwargs)

    @app.middleware("http")
    async def timing(request, call_next):
        start = monotonic()
        is_trace = request.method == "GET" and request.url.path.startswith("/api/v1/orchestrator/")
        timer = None
        if is_trace:
            timer = Timer(3.5, dump, args=("asgi_request",))
            timer.daemon = True
            timer.start()
        try:
            response = await call_next(request)
            if is_trace and (monotonic() - start >= 0.15 or response.status_code != 200):
                record("trace_response", status=response.status_code, **details(start))
            return response
        finally:
            if timer is not None:
                timer.cancel()

    lifespan = app.router.lifespan_context

    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def with_heartbeat(app):
        async def heartbeat():
            while True:
                start = monotonic()
                await asyncio.sleep(0.05)
                if monotonic() - start >= 0.25:
                    record("event_loop_delay", **details(start))

        async with lifespan(app):
            pulse = asyncio.create_task(heartbeat())
            try:
                yield
            finally:
                pulse.cancel()
                await asyncio.gather(pulse, return_exceptions=True)

    app.router.lifespan_context = with_heartbeat
    return app


def dump(where):
    record("stall", phase=where)
    faulthandler.dump_traceback()


def opened(self, request, *args, **kwargs):
    if not isinstance(request, Request) or "/api/v1/orchestrator/" not in request.full_url:
        return open_http(self, request, *args, **kwargs)
    timer = Timer(3.5, dump, args=("client_wait",))
    timer.daemon = True
    start = monotonic()
    timer.start()
    try:
        return open_http(self, request, *args, **kwargs)
    finally:
        timer.cancel()
        if monotonic() - start >= 0.15:
            record("client_return", **details(start))


def observed(method, phase):
    @wraps(method)
    def wrapper(*args, **kwargs):
        start = monotonic()
        try:
            return method(*args, **kwargs)
        finally:
            if monotonic() - start >= 0.15:
                record("stage_wait", phase=phase, **details(start))
    return wrapper


def instrument(test):
    @wraps(test)
    def wrapped(*args, **kwargs):
        with patch.object(terminal, "create_app", app_factory), \
                patch.object(sqlite3, "connect", observed_connect), \
                patch.object(OpenerDirector, "open", opened), \
                patch.object(terminal_jobs.Jobs, "get", observed(terminal_jobs.Jobs.get, "job_get")), \
                patch.object(terminal_orchestrator, "read_trace", observed(terminal_orchestrator.read_trace, "checkpoint_trace")), \
                patch.object(terminal_broker, "accounting_history", observed(terminal_broker.accounting_history, "accounting")):
            return test(*args, **kwargs)
    return wrapped


connect = sqlite3.connect
create_app = terminal.create_app
open_http = OpenerDirector.open


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
    from test_v6_mission22b import Mission22BTests
    name = "test_terminal_secret_endpoint_and_security_status"
    with patch.object(Mission22BTests, name, instrument(getattr(Mission22BTests, name))):
        if sys.argv[1] == "--full":
            from tools.run_ci_tests import main as run_all
            return run_all()
        results = Counter()
        for iteration in range(1, int(sys.argv[1]) + 1):
            start = monotonic()
            result = unittest.TextTestRunner(verbosity=2).run(Mission22BTests(name))
            status = "pass" if result.wasSuccessful() and not result.skipped else "fail"
            results[status] += 1
            record("iteration", iteration=iteration, status=status, **details(start))
        record("summary", **results)
        return bool(results["fail"])


if __name__ == "__main__":
    raise SystemExit(main())
