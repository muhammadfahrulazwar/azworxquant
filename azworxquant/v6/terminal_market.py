"""Authenticated market captures, a bounded synthetic capture control and read-only candles."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
import sqlite3
from threading import Lock
from typing import Any, Literal

from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from azworxquant.v6.candles import CandleAggregator
from azworxquant.v6.market_captures import ingest, snapshot
from azworxquant.v6.market_metadata import spot_metadata
from azworxquant.v6.trading_gateway import BINANCE_TIMEFRAMES

# Only these (source, symbol, timeframe-minutes) combinations are served.
CANDLE_ALLOWLIST = frozenset({
    ("synthetic", "XAU/USD", 1), ("synthetic", "XAU/USD", 5), ("synthetic", "XAU/USD", 15),
    ("binance", "BTC/USDT", 1),
})
CANDLE_PROVENANCE = {"synthetic": "SYNTHETIC", "binance": "READ-ONLY MARKET", "mt5": "READ-ONLY MARKET"}
MAX_CANDLES = 200
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


class CaptureRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    month: Literal["2025-01", "2025-02", "2025-03"]


def validate_candle_request(source: Any, symbol: Any, timeframe: Any, limit: Any = MAX_CANDLES,
                            *, catalog=None) -> tuple:
    """Return ``(source, symbol, minutes, limit)`` or raise ``ValueError('unsupported_candle_request')``.

    ``timeframe`` and ``limit`` may be ints or plain decimal-digit strings (query values).
    """
    def whole(value):
        if type(value) is int:
            return value
        if isinstance(value, str) and re.fullmatch(r"[0-9]{1,4}", value):
            return int(value)
        raise ValueError("unsupported_candle_request")

    minutes, count = whole(timeframe), whole(limit)
    if not isinstance(source, str) or not isinstance(symbol, str) or not 1 <= count <= MAX_CANDLES:
        raise ValueError("unsupported_candle_request")
    if ((source, symbol, minutes) not in CANDLE_ALLOWLIST
            and not (source == "binance" and catalog and minutes in catalog.get(symbol, ()))):
        raise ValueError("unsupported_candle_request")
    return source, symbol, minutes, count


def _iso(stamp: datetime) -> str:
    return stamp.astimezone(timezone.utc).isoformat()


def synthetic_candles(timeframe: int, limit: int = MAX_CANDLES) -> list[dict[str, str]]:
    """Closed bars of the latest integrity-verified Strategy Lab session.

    ``CandleAggregator`` accepts one ordered dataset per instance and each fixture
    session is parsed separately (distinct ``source_sha256``), so sessions cannot be
    concatenated; the latest session ``sessions[-1]`` is used deterministically.
    Raises ``ValueError`` when the fixture integrity check fails.
    """
    from azworxquant.v6.strategy_lab import fixture

    _recipe, sessions = fixture()
    aggregator = CandleAggregator()
    bars = [bar for tick in sessions[-1].ticks for bar in aggregator.add(tick) if bar.minutes == timeframe]
    return [{"start_utc": _iso(bar.start), "open": str(bar.open), "high": str(bar.high),
             "low": str(bar.low), "close": str(bar.close)} for bar in bars[-limit:]]


def public_candles(exchange, timeframe: int, limit: int, now: datetime, symbol="BTC/USDT") -> list[dict[str, str]]:
    """Closed, OHLC-valid public spot bars from an injected read-only CCXT exchange.

    Open bars, malformed rows and duplicated timestamps are dropped. Returns at most
    ``min(limit, 200)`` newest bars in ascending time order.
    """
    count = max(0, min(limit, MAX_CANDLES))
    interval = BINANCE_TIMEFRAMES[timeframe]
    rows = exchange.fetch_ohlcv(symbol, interval, limit=min(count + 1, MAX_CANDLES + 1))
    return closed_candles(rows, timeframe, count, now)


def closed_candles(rows, timeframe: int, count: int, now: datetime) -> list[dict[str, str]]:
    width = timeframe * 60_000
    delta = now - _EPOCH
    now_ms = (delta.days * 86_400 + delta.seconds) * 1000 + delta.microseconds // 1000
    valid: dict[int, dict[str, str]] = {}
    duplicate: set[int] = set()
    for row in rows or ():
        try:
            stamp = row[0]
            if type(stamp) is not int or stamp < 0 or stamp % width or stamp + width > now_ms:
                continue
            opening, high, low, close = (Decimal(str(value)) for value in row[1:5])
        except (TypeError, IndexError, KeyError, ValueError, InvalidOperation):
            continue
        if (not all(value.is_finite() for value in (opening, high, low, close))
                or not 0 < low <= min(opening, close) <= max(opening, close) <= high):
            continue
        if stamp in valid:
            duplicate.add(stamp)
        valid[stamp] = {"start_utc": _iso(_EPOCH + timedelta(milliseconds=stamp)), "open": str(opening),
                        "high": str(high), "low": str(low), "close": str(close)}
    ordered = [valid[stamp] for stamp in sorted(valid) if stamp not in duplicate]
    return ordered[-count:] if count else []


def candle_response(source: str, symbol: str, timeframe: int, limit: int, *, exchange_factory=None,
                    now: datetime | None = None) -> dict[str, Any]:
    """Build the candle payload for a validated request; raise on any source failure."""
    observed = now or datetime.now(timezone.utc)
    if source == "synthetic":
        bars = synthetic_candles(timeframe, limit)
    else:
        if exchange_factory is None:
            from azworxquant.v6.trading_gateway import _ccxt_public_exchange

            def exchange_factory():
                return _ccxt_public_exchange("binance", False)  # public, spot, no keys
        bars = public_candles(exchange_factory(), timeframe, limit, observed, symbol)
    return {"source": source, "symbol": symbol, "timeframe": timeframe,
            "provenance": CANDLE_PROVENANCE[source], "observed_utc": _iso(observed), "bars": bars}


def mount_market(app, root: Path):
    gate = Lock()

    @app.get("/api/v1/market/candles")
    def candles(source: str = "", symbol: str = "", timeframe: str = "", limit: str = str(MAX_CANDLES)):
        if source == "mt5":
            from azworxquant.v6.trading_gateway import MT5_TIMEFRAMES, _MT5_SYMBOL, mt5_demo_bars

            allowed = symbol.startswith("MT5:") and _MT5_SYMBOL.fullmatch(symbol[4:])
            if (not allowed or timeframe not in {str(m) for m in MT5_TIMEFRAMES}
                    or not re.fullmatch(r"[0-9]{1,4}", limit) or not 1 <= int(limit) <= MAX_CANDLES):
                return JSONResponse({"error": "unsupported_candle_request"}, status_code=400)
            minutes, count = int(timeframe), int(limit)
            now = datetime.now(timezone.utc)
            try:
                rates = mt5_demo_bars(app.state.mt5_demo_connector(), symbol[4:], minutes, count)
                bars = closed_candles(rates, minutes, count, now)
            except Exception:
                return JSONResponse({"error": "candles_unavailable"}, status_code=503)
            return {"source": source, "symbol": symbol, "timeframe": minutes,
                    "provenance": CANDLE_PROVENANCE[source], "observed_utc": _iso(now), "bars": bars}
        exchange = None
        try:
            request = validate_candle_request(source, symbol, timeframe, limit)
        except ValueError:
            from azworxquant.v6.trading_gateway import _BINANCE_SYMBOL, _ccxt_public_exchange, binance_spot_catalog

            if (source != "binance" or not _BINANCE_SYMBOL.fullmatch(symbol)
                    or not re.fullmatch(r"[0-9]{1,4}", timeframe) or int(timeframe) not in BINANCE_TIMEFRAMES
                    or not re.fullmatch(r"[0-9]{1,4}", limit) or not 1 <= int(limit) <= MAX_CANDLES):
                return JSONResponse({"error": "unsupported_candle_request"}, status_code=400)
            try:
                exchange = _ccxt_public_exchange("binance", False)
                catalog = binance_spot_catalog(exchange)
            except Exception:
                return JSONResponse({"error": "candles_unavailable"}, status_code=503)
            try:
                request = validate_candle_request(source, symbol, timeframe, limit, catalog=catalog)
            except ValueError:
                return JSONResponse({"error": "unsupported_candle_request"}, status_code=400)
        try:
            return candle_response(*request, **({"exchange_factory": lambda: exchange} if exchange is not None else {}))
        except Exception:  # dependency missing, network, integrity or malformed upstream
            return JSONResponse({"error": "candles_unavailable"}, status_code=503)

    @app.get("/api/v1/market/captures")
    def captures(source: Literal["synthetic", "binance_vision"] = "synthetic"):
        try:
            return snapshot(root, source)
        except (ValueError, OSError, TypeError, KeyError, sqlite3.Error):
            return JSONResponse({"error": "market_integrity_or_access_unavailable"}, status_code=409)

    @app.get("/api/v1/market/spot-metadata")
    def metadata():
        try:
            return {"spot_metadata": spot_metadata(root)}
        except (ValueError, OSError, TypeError, KeyError, AttributeError):
            return JSONResponse({"error": "market_metadata_integrity_unavailable"}, status_code=409)

    @app.post("/api/v1/market/fixture-capture")
    def capture(body: CaptureRequest):
        if not gate.acquire(blocking=False):
            return JSONResponse({"error": "market_capture_in_progress"}, status_code=409)
        try:
            return ingest(root, body.month, fixture=True)
        except (ValueError, OSError, TypeError, KeyError, sqlite3.Error):
            return JSONResponse({"error": "market_capture_unavailable"}, status_code=409)
        finally:
            gate.release()
