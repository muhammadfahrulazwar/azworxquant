from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from http.cookiejar import CookieJar
import json
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep
from urllib.request import build_opener, HTTPCookieProcessor, Request

import uvicorn

from azworxquant.v6.orchestrator import SessionConfig
from azworxquant.v6.terminal import create_app


with TemporaryDirectory() as temp:
    journal = sys.argv[1] if len(sys.argv) > 1 else "delete"
    assert journal in {"delete", "wal"}
    print(json.dumps({"checkpoint_journal": journal}), flush=True)
    workspace = Path(temp).resolve() / "workspace"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    origin = f"http://127.0.0.1:{port}"
    token = "local-diagnostic-bootstrap-only-123456789"
    app = create_app(workspace, port=port, bootstrap_token=token)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    thread = Thread(target=server.run, daemon=True)
    thread.start()

    def request(path, data=None):
        body = json.dumps(data).encode() if data else None
        headers = {"Origin": origin, "X-AQ-Local": "1", "Content-Type": "application/json"}
        with opener.open(Request(origin + "/api/v1/" + path, data=body, headers=headers), timeout=5) as response:
            return response.status, json.load(response)

    def duration(path):
        start = monotonic()
        try:
            status, _ = request(path)
        except TimeoutError:
            status = "timeout"
        return {"path": path.split("/")[0], "status": status, "seconds": round(monotonic() - start, 3)}

    try:
        deadline = monotonic() + 5
        while not server.started and monotonic() < deadline:
            sleep(0.03)
        assert server.started
        opener = build_opener(HTTPCookieProcessor(CookieJar()))
        assert request("session", {"token": token})[0] == 200
        cfg = SessionConfig()
        spec = {"kind": "orchestrator", "session": cfg.__dict__}
        job = "e" * 32
        with closing(sqlite3.connect(workspace / "jobs.sqlite")) as db, db:
            db.execute("INSERT INTO jobs(id,spec,state,stage,created) VALUES (?,?,'running','starting','fixture')",
                       (job, json.dumps(spec)))
        root = workspace / job
        root.mkdir()
        checkpoint = root / "orchestrator.sqlite"
        with closing(sqlite3.connect(checkpoint)) as db, db:
            assert db.execute(f"PRAGMA journal_mode={journal}").fetchone()[0] == journal
            db.execute("CREATE TABLE checkpoints(sequence INTEGER PRIMARY KEY, payload TEXT, seal TEXT)")
        query = "orchestrator/" + job
        assert request(query)[0] == 200
        child = """
import sqlite3, sys
with sqlite3.connect(sys.argv[1]) as db:
    db.execute("BEGIN EXCLUSIVE")
    print("locked", flush=True)
    sys.stdin.readline()
"""
        with subprocess.Popen([sys.executable, "-c", child, str(checkpoint)],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as writer:
            assert writer.stdout.readline().strip() == "locked"
            try:
                with ThreadPoolExecutor(2) as pool:
                    trace = pool.submit(duration, query)
                    sleep(0.2)
                    health = pool.submit(duration, "health")
                    print(json.dumps(health.result()), flush=True)
                    print(json.dumps(trace.result()), flush=True)
            finally:
                writer.stdin.write("release\n")
                writer.stdin.flush()
        print(json.dumps(duration(query)), flush=True)
    finally:
        server.should_exit = True
        thread.join(timeout=8)
        assert not thread.is_alive()
