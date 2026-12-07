"""Public chart tick capture and offset checks, not a closed-bar source."""
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os

from .core import (CHANNEL, DataError, GateBlocked, PayloadError, QualityError,
                   RawStore, Receipt, TransportError, decode, epoch_seconds, fixed, utc)

URL = "wss://ws3.indodax.com/ws/"
MAX_FRAMES = 1000


def subscribe() -> dict:
    return {"method": 1, "params": {"channel": CHANNEL}, "id": 2}


def ping() -> dict:
    return {"method": 7, "id": 3}


@dataclass(frozen=True)
class Tick:
    timestamp: datetime
    sequence: int
    price: str
    volume: str


class StreamTracker:
    """One connection epoch. Any discontinuity requires REST catch-up and a fresh epoch."""
    def __init__(self, store: RawStore, *, fixture: bool = True):
        self.store = store
        self.fixture = fixture
        self.epoch = None
        self.offset = None
        self.last_key = None
        self.last_tick = None
        self.last_receipt = None
        self.needs_recovery = True

    def begin(self, ack: bytes) -> None:
        if not self.fixture:
            self.store.approval.require()
        obj = decode(ack)
        try:
            r = obj["result"]
            if obj["id"] != 2 or r["recoverable"] is not True:
                raise ValueError("Unexpected subscription acknowledgement")
            if not isinstance(r["epoch"], str) or not r["epoch"] or type(r["offset"]) is not int or r["offset"] < 0:
                raise ValueError("Invalid epoch/offset")
            self.epoch, self.offset = r["epoch"], r["offset"]
            self.last_key = self.last_tick = self.last_receipt = None
            self.needs_recovery = False
        except (KeyError, TypeError, ValueError) as exc:
            self.needs_recovery = True
            raise PayloadError("Invalid subscription acknowledgement") from exc

    def disconnect(self) -> None:
        self.needs_recovery = True

    def ingest(self, payload: bytes, received: datetime) -> tuple[Tick, ...]:
        key = self.store.put(Receipt("fixture" if self.fixture else "public", CHANNEL,
                                     {"channel": CHANNEL}, received, 200, payload))
        try:
            if self.needs_recovery:
                raise QualityError("Stream needs recovery")
            obj = decode(payload)
            result = obj["result"]
            if result["channel"] != CHANNEL:
                raise QualityError("Wrong stream channel")
            packet = result["data"]
            offset = packet["offset"]
            if type(offset) is not int or offset < 0:
                raise PayloadError("Invalid stream offset")
            if self.last_receipt is not None and received < self.last_receipt:
                raise QualityError("Stream receipt regression")
            if offset == self.offset and self.last_key is not None:
                if self.store.read(self.last_key).payload == payload:
                    self.last_receipt = received
                    return ()
                raise QualityError("Conflicting stream offset")
            if offset != self.offset + 1:
                raise QualityError("Stream offset gap/regression")
            values = packet["data"]
            if not isinstance(values, list) or not values:
                raise PayloadError("Expected nonempty ticks")
            ticks = []
            previous = self.last_tick
            for row in values:
                if not isinstance(row, list) or len(row) != 4 or type(row[1]) is not int or row[1] < 0:
                    raise PayloadError("Invalid tick")
                tick = Tick(epoch_seconds(row[0]), row[1], fixed(row[2]), fixed(row[3]))
                if tick.price == "0" or tick.timestamp > utc(received):
                    raise QualityError("Invalid tick time/price")
                if previous and (tick.timestamp < previous.timestamp or tick.sequence <= previous.sequence):
                    raise QualityError("Tick timestamp/sequence regression")
                ticks.append(tick)
                previous = tick
            self.offset, self.last_key, self.last_tick, self.last_receipt = offset, key, previous, received
            return tuple(ticks)
        except (KeyError, TypeError, ValueError) as exc:
            self.disconnect()
            self.store.quarantine("Stream rejection", [key])
            if isinstance(exc, DataError):
                raise
            raise PayloadError("Malformed stream frame") from exc


def capture_public(store: RawStore, public_documented_token: str, *, max_frames: int = 100,
                   clock=lambda: datetime.now(timezone.utc)):
    """Candidate bounded session; no automatic background reconnect.

    Caller supplies only the static token published in official public docs.
    Never supply account credentials. After any disconnect call REST recover()
    before starting another session. Ticks are observations, never final bars.
    """
    store.approval.require()
    if os.environ.get("AQ_MODE", "paper") != "paper":
        raise GateBlocked("Non-paper mode")
    if type(max_frames) is not int or not 1 <= max_frames <= MAX_FRAMES:
        raise DataError("Frame budget exceeded")
    if not public_documented_token:
        raise GateBlocked("Official public static token required")
    # Transport adoption is intentionally blocked until audited. No import or
    # connection merely because an installed library happens to be present.
    raise GateBlocked("WebSocket transport dependency has not passed adoption audit")
