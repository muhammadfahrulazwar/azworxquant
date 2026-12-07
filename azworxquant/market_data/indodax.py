"""Public-only historical collector. No credentials, redirects or arbitrary URLs."""
from dataclasses import dataclass
from datetime import datetime, timezone
import os
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .core import (DataError, GateBlocked, HOUR, HISTORY, MAX_BYTES, RawStore,
                   Receipt, TransportError, hour, missing_ranges, reconcile, utc,
                   validate_range)

BASE = "https://indodax.com"
PAGE_HOURS = 24
MAX_ATTEMPTS = 3
MIN_INTERVAL = 2.0
TIMEOUT = 10.0


@dataclass(frozen=True)
class Response:
    status: int
    body: bytes
    retry_after: str = ""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def public_get(params: dict) -> Response:
    # Repeat the allowlist here, even if called outside Collector.
    if os.environ.get("AQ_MODE", "paper") != "paper":
        raise GateBlocked("Non-paper mode")
    if set(params) != {"symbol", "tf", "from", "to"} or params["symbol"] != "BTCIDR" or params["tf"] != "60":
        raise DataError("Only BTC/IDR hourly history allowed")
    if any(type(params[k]) is not int for k in ("from", "to")) or not 0 < params["to"] - params["from"] <= PAGE_HOURS * 3600:
        raise DataError("Invalid public page bounds")
    req = Request(BASE + HISTORY + "?" + urlencode(params),
                  headers={"Accept": "application/json", "User-Agent": "AzworxQuant/0.1"},
                  method="GET")
    opener = build_opener(NoRedirect())
    try:
        try:
            response = opener.open(req, timeout=TIMEOUT)
        except HTTPError as exc:
            response = exc
        with response:
            body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise TransportError("Response exceeds byte limit")
            return Response(response.code, body, response.headers.get("Retry-After", ""))
    except (URLError, OSError, TimeoutError) as exc:
        raise TransportError("Public network failure") from exc


class Collector:
    def __init__(self, store: RawStore, *, fixture: bool = False, transport=None,
                 clock=None, sleep=time.sleep, monotonic=time.monotonic):
        self.store = store
        self.fixture = fixture
        if fixture and transport is None:
            raise DataError("Fixture transport must be explicit")
        if not fixture and transport is not None:
            raise DataError("Real transport is fixed to official endpoint")
        self.transport = transport or public_get
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.sleep = sleep
        self.monotonic = monotonic
        self.next_request = 0.0

    def _page(self, start, end) -> str:
        params = {"symbol": "BTCIDR", "tf": "60",
                  "from": int(start.timestamp()), "to": int(end.timestamp())}
        last = None
        for attempt in range(MAX_ATTEMPTS):
            delay = self.next_request - self.monotonic()
            if delay > 0:
                self.sleep(delay)
            self.next_request = self.monotonic() + MIN_INTERVAL
            try:
                res = self.transport(dict(params))
            except (TransportError, OSError, TimeoutError) as exc:
                last = exc
                if attempt + 1 < MAX_ATTEMPTS:
                    self.sleep(2 ** attempt)
                continue
            key = self.store.put(Receipt("fixture" if self.fixture else "public",
                                         HISTORY, params, utc(self.clock()), res.status, res.body))
            if res.status == 200:
                return key
            last = TransportError("HTTP " + str(res.status))
            if res.status not in (408, 429, 500, 502, 503, 504):
                raise last
            if attempt + 1 < MAX_ATTEMPTS:
                wait = 2 ** attempt
                if res.retry_after:
                    # Do not retry early for unsupported or excessive Retry-After.
                    if not res.retry_after.isascii() or not res.retry_after.isdigit() or len(res.retry_after) > 3:
                        raise TransportError("Unsupported Retry-After; stop")
                    wait = max(wait, int(res.retry_after))
                    if wait > 60:
                        raise TransportError("Retry-After exceeds budget; stop")
                self.sleep(wait)
        raise TransportError("Retry budget exhausted") from last

    def collect(self, start: datetime, end: datetime) -> tuple[str, ...]:
        if os.environ.get("AQ_MODE", "paper") != "paper":
            raise GateBlocked("Non-paper mode")
        if not self.fixture:
            self.store.approval.require()
        validate_range(start, end)
        now = utc(self.clock())
        if end > hour(now.replace(minute=0, second=0, microsecond=0)):
            raise DataError("Requested interval includes unclosed bar")
        keys = []
        cursor = start
        while cursor < end:
            stop = min(cursor + PAGE_HOURS * HOUR, end)
            keys.append(self._page(cursor, stop))
            cursor = stop
        return tuple(keys)

    def recover(self, start, end, previous=()):
        """Bounded REST catch-up after restart/disconnect; no fabricated bars."""
        validate_range(start, end)
        keys = list(previous)
        partial = reconcile(self.store, keys, start, end, complete=False)
        for left, right in missing_ranges(start, end, partial):
            keys.extend(self.collect(left, right))
        return tuple(keys), reconcile(self.store, keys, start, end)
