"""Read-only BTC/USDT spot metadata from an operator-reviewed exchange-info snapshot."""

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from azworxquant.market_data.core import checksum, publish
from azworxquant.v6.ai_gateway import strict_json
from azworxquant.v6.ledger import encode
from azworxquant.v6.terminal_jobs import safe_file

FILENAME = "binance-spot-metadata.json"
MAX_INPUT = 2 * 1024 * 1024


def positive_decimal(value: str) -> str:
    if not isinstance(value, str) or len(value) > 32:
        raise ValueError("invalid decimal metadata")
    try:
        value = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("invalid decimal metadata") from exc
    if not value.is_finite() or not 0 < value <= 10**12 or value.as_tuple().exponent < -18:
        raise ValueError("invalid decimal metadata")
    return format(value, "f")


def parse_exchange_info(raw: bytes) -> dict:
    body = strict_json(raw)
    markets = body["symbols"]
    market, = (item for item in markets if item.get("symbol") == "BTCUSDT")
    if (market.get("baseAsset") != "BTC" or market.get("quoteAsset") != "USDT"
            or market.get("isSpotTradingAllowed") is not True
            or any(key in market for key in ("contractType", "deliveryDate", "expiryDate",
                                              "underlying", "marginAsset", "tradability"))):
        raise ValueError("expected BTC/USDT spot metadata")
    filters = market["filters"]
    by_type = {item["filterType"]: item for item in filters}
    if len(filters) != len(by_type):
        raise ValueError("duplicate exchange filter")
    notional = by_type.get("NOTIONAL") or by_type["MIN_NOTIONAL"]
    return {
        "symbol": "BTC/USDT", "venue": "Binance Spot", "source": "operator-reviewed exchangeInfo snapshot",
        "price_tick": positive_decimal(by_type["PRICE_FILTER"]["tickSize"]),
        "quantity_step": positive_decimal(by_type["LOT_SIZE"]["stepSize"]),
        "minimum_quantity": positive_decimal(by_type["LOT_SIZE"]["minQty"]),
        "minimum_notional": positive_decimal(notional["minNotional"]),
        "source_sha256": checksum(raw),
    }


def import_exchange_info(root: Path, source: Path, expected_sha256: str) -> dict:
    with source.open("rb") as stream:
        raw = stream.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT or checksum(raw) != expected_sha256:
        raise ValueError("exchange-info size or SHA-256 mismatch")
    result = parse_exchange_info(raw)
    path = root / FILENAME
    if path.exists() or path.is_symlink():
        saved = spot_metadata(root)
        if saved is None or saved["source_sha256"] != expected_sha256:
            raise ValueError("workspace already contains a different exchange-info snapshot")
        return saved
    metadata = {
        "schema": 1, "source_sha256": expected_sha256,
        "imported_at": datetime.now(timezone.utc).isoformat(), "raw": raw.decode("utf-8"),
    }
    publish(path, encode({"metadata": metadata, "sha256": checksum(encode(metadata).encode())}).encode())
    return {**result, "imported_at": metadata["imported_at"]}


def spot_metadata(root: Path) -> dict | None:
    path = root / FILENAME
    if not (path.exists() or path.is_symlink()):
        return None
    receipt = strict_json(safe_file(root, FILENAME, limit=6 * MAX_INPUT + 4096).read_bytes())
    saved = receipt["metadata"]
    if checksum(encode(saved).encode()) != receipt["sha256"]:
        raise ValueError("exchange-info integrity mismatch")
    raw = saved["raw"].encode("utf-8")
    if saved["schema"] != 1 or len(raw) > MAX_INPUT or checksum(raw) != saved["source_sha256"]:
        raise ValueError("exchange-info integrity mismatch")
    imported = datetime.fromisoformat(saved["imported_at"])
    if imported.utcoffset() != timezone.utc.utcoffset(imported):
        raise ValueError("expected UTC import time")
    return {**parse_exchange_info(raw), "imported_at": imported.isoformat()}
