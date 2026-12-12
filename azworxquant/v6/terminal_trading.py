"""FastAPI routes for Trading Gateway, Paper Engine, Settings, and Autonomous Workflow."""

from __future__ import annotations

from asyncio import Lock, Task, create_task, gather, shield, to_thread
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
from threading import Lock as ThreadLock
from time import monotonic
from typing import Any, Callable, Literal, Mapping

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from azworxquant.v6.autonomous_runner import AutonomousStrategyRunner, RunnerConfig
from azworxquant.v6.paper_engine import EngineConfig, OperatingMode, PaperTradingEngine
from azworxquant.v6.settings_storage import SettingsPersistError, SettingsReadError, mutate_settings, read_settings, read_risk_projection
from azworxquant.v6.settings_urls import validate_ai_base_url, validate_http_url as _validate_http_url
from azworxquant.v6.terminal_broker import accounting_history
from azworxquant.v6.trading_ai import _build_session_cfg, request_ai_trading_decision
from azworxquant.v6.trading_gateway import (
    CCXTConnector,
    MT5Connector,
    MT5_TIMEFRAMES,
    PaperConnector,
    SolanaRPCConnector,
    SyntheticMarketAdapter,
    _BINANCE_SYMBOL,
    _MT5_SYMBOL,
    _ccxt_public_exchange,
    binance_spot_catalog,
    fetch_binance_last_closed_bar,
    fetch_ccxt_public_quote,
    fetch_mt5_demo_quote,
    mt5_demo_catalog,
)


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ModeUpdate(_StrictModel):
    mode: OperatingMode


class SignalRequest(_StrictModel):
    symbol: str = Field(default="XAU/USD", min_length=1, max_length=32)
    decision: Literal["BUY", "SELL", "HOLD"]
    price: str = Field(min_length=1, max_length=32)
    qty: str = Field(default="1.0", min_length=1, max_length=32)
    strategy: str = Field(default="S2", min_length=1, max_length=32)
    reason: str = Field(default="", max_length=512)
    client_order_id: str | None = Field(default=None, max_length=64)


class ApproveRequest(_StrictModel):
    order_id: str = Field(min_length=1, max_length=64)
    current_price: str | None = Field(default=None, max_length=32)


class ResetRequest(_StrictModel):
    starting_balance: str = Field(default="10000.00", min_length=1, max_length=32)


class TickRequest(_StrictModel):
    symbol: str = Field(default="XAU/USD", min_length=1, max_length=32)
    price: str = Field(min_length=1, max_length=32)


class AIAnalyzeRequest(_StrictModel):
    symbol: str = Field(default="XAU/USD", min_length=1, max_length=32)
    price: str = Field(min_length=1, max_length=32)
    trend: str = Field(default="neutral", max_length=32)
    volatility: str = Field(default="normal", max_length=32)
    source: str = Field(default="synthetic-fixture", max_length=64)


class RunnerStartRequest(_StrictModel):
    symbol: str = Field(default="XAU/USD", min_length=1, max_length=32)
    strategy: str = Field(default="S2", min_length=1, max_length=32)
    qty: str = Field(default="0.5", min_length=1, max_length=32)
    feed_source: Literal["synthetic", "ccxt", "mt5"] = "synthetic"
    decision_mode: Literal["deterministic", "ai"] = "deterministic"


class SettingsUpdate(_StrictModel):
    ai_base_url: str = Field(default="http://localhost:20128/v1", max_length=256)
    ai_api_key: str = Field(default="", max_length=256)
    ai_combo: str = Field(default="azworxquant", max_length=128)
    mt5_login: str = Field(default="", max_length=64)
    mt5_server: str = Field(default="", max_length=128)
    mt5_password: str = Field(default="", max_length=256)
    ccxt_exchange: str = Field(default="binance", max_length=32)
    ccxt_testnet: bool = True
    ccxt_api_key: str = Field(default="", max_length=256)
    ccxt_api_secret: str = Field(default="", max_length=256)
    solana_rpc_url: str = Field(default="https://api.mainnet-beta.solana.com", max_length=256)
    solana_wallet: str = Field(default="", max_length=64)
    starting_balance: str = Field(default="10000.00", max_length=32)
    max_drawdown_pct: str = Field(default="15.0", max_length=16)


_SECRET_KEYS = ("ai_api_key", "mt5_password", "ccxt_api_key", "ccxt_api_secret")


def _validate_operational_settings(loaded: Mapping[str, Any]) -> dict[str, Any]:
    """Validate trusted connector fields; clamp risk separately per Requirement 11.5."""
    for key, validator in (("ai_base_url", validate_ai_base_url), ("solana_rpc_url", _validate_http_url)):
        if key in loaded:
            value = loaded[key]
            if not isinstance(value, str):
                raise ValueError("invalid persisted settings endpoint")
            try:
                validator(value, allow_empty=True)
            except ValueError:
                raise ValueError("invalid persisted settings endpoint") from None
    try:
        known = {key: value for key, value in loaded.items() if key != "risk"}
        defaults = SettingsUpdate.model_validate(known, strict=True).model_dump()
        balance = Decimal(defaults["starting_balance"])
        if not balance.is_finite() or balance <= 0:
            raise ValueError()
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("invalid persisted settings fields") from None
    for key in _SECRET_KEYS:
        defaults.pop(key, None)
    stored = loaded.get("risk")
    if isinstance(stored, dict):
        # Preserve the valid risk values; do not echo arbitrary nested junk.
        defaults["risk"] = {key: value for key, value in stored.items()
                            if key in RISK_CEILINGS and _parse_limit(key, value) is not None}
    return defaults


def _load_operational_settings(path: Path) -> dict[str, Any]:
    """Strict, side-effect-free trusted read. No compatibility fallback."""
    try:
        loaded = read_settings(path)
    except SettingsReadError:
        raise ValueError("settings_read_failed") from None
    return _validate_operational_settings(loaded)


def _validate_for_mutation(raw: dict[str, Any]) -> None:
    try:
        _validate_operational_settings(raw)
    except ValueError:
        raise SettingsReadError("settings_read_failed") from None


def _strip_legacy_plaintext_secrets(path: Path) -> bool:
    """Migrate only a trusted document, under the same RMW lock."""
    def strip(raw: dict[str, Any]) -> dict[str, Any] | None:
        _validate_for_mutation(raw)
        if any(bool(raw.get(k)) for k in _SECRET_KEYS):
            return {k: v for k, v in raw.items() if k not in _SECRET_KEYS}
        return None

    return mutate_settings(path, strip)


def _load_settings(path: Path) -> dict[str, Any]:
    """Compatibility risk projection for P10/P9, not operational settings."""
    return {"risk": _risk_to_json(load_risk(read_risk_projection(path)))}


def _redact_settings(raw: dict[str, Any], session_secrets: dict[str, str] | None = None) -> dict[str, Any]:
    safe = dict(raw)
    secrets = session_secrets or {}
    for secret_key in _SECRET_KEYS:
        has_val = bool(secrets.get(secret_key, ""))
        safe[secret_key] = "***" if has_val else ""
        safe[f"has_{secret_key}"] = has_val
    return safe


# Risk limits are tighten-only. Each ceiling is the shipped dataclass default, so
# no persisted value or submission can ever exceed what the engine ships with.
_ENGINE_DEFAULTS = EngineConfig()
_RUNNER_DEFAULTS = RunnerConfig()
RISK_CEILINGS: dict[str, Decimal] = {
    "max_drawdown_pct": _ENGINE_DEFAULTS.max_drawdown_pct,
    "max_position_pct": _ENGINE_DEFAULTS.max_position_pct,
    "max_aggregate_exposure_pct": _ENGINE_DEFAULTS.max_aggregate_exposure_pct,
    "stop_loss_pct": _RUNNER_DEFAULTS.stop_loss_pct,
    "take_profit_pct": _RUNNER_DEFAULTS.take_profit_pct,
}
_ENGINE_RISK_KEYS = ("max_drawdown_pct", "max_position_pct", "max_aggregate_exposure_pct")
_RUNNER_RISK_KEYS = ("stop_loss_pct", "take_profit_pct")

# Persisted layout in trading_settings.json: a nested object of decimal strings,
#   "risk": {"max_drawdown_pct": "10", "stop_loss_pct": "0.01", ...}
# The "risk" object is the only authoritative source for Risk_Limits. The legacy
# top-level "max_drawdown_pct" connector-settings field is ignored for risk.
RISK_SETTINGS_KEY = "risk"


def _parse_limit(key: str, value: object) -> Decimal | None:
    """Return the limit as a Decimal iff finite, > 0 and <= its ceiling; else None."""
    ceiling = RISK_CEILINGS.get(key)
    if ceiling is None or isinstance(value, bool):
        return None
    if isinstance(value, float):
        value = str(value)
    if not isinstance(value, (str, int, Decimal)):
        return None
    try:
        parsed = Decimal(value)
    except (InvalidOperation, ValueError, TypeError):
        return None
    if not parsed.is_finite() or parsed <= 0 or parsed > ceiling:
        return None
    return parsed


def clamp_risk(raw: Mapping[str, object], current: Mapping[str, Decimal] | None = None) -> dict[str, Decimal]:
    """Validate a submitted partial limit map and merge it over ``current``.

    Every submitted key must be a known Risk_Limit whose value is a finite
    decimal with ``0 < v <= ceiling``; otherwise ``ValueError("risk_limit_out_of_bounds")``
    is raised and nothing is applied. Missing keys keep the ``current`` value
    (itself clamped to the ceiling). Pure: inputs are not mutated.
    """
    if not isinstance(raw, Mapping):
        raise ValueError("risk_limit_out_of_bounds")
    merged = load_risk({RISK_SETTINGS_KEY: dict(current or {})})
    for key, value in raw.items():
        parsed = _parse_limit(key, value) if isinstance(key, str) else None
        if parsed is None:
            raise ValueError("risk_limit_out_of_bounds")
        merged[key] = parsed
    return merged


def load_risk(settings: Mapping[str, Any]) -> dict[str, Decimal]:
    """Return startup Risk_Limits from persisted settings.

    For each key the value under ``settings["risk"]`` is used iff it is a
    str/int/float/Decimal (not bool) parsing to a finite decimal with
    ``0 < v <= ceiling``; any missing or invalid value falls back to the ceiling.
    """
    stored = settings.get(RISK_SETTINGS_KEY) if isinstance(settings, Mapping) else None
    if not isinstance(stored, Mapping):
        stored = {}
    limits: dict[str, Decimal] = {}
    for key, ceiling in RISK_CEILINGS.items():
        parsed = _parse_limit(key, stored.get(key))
        limits[key] = parsed if parsed is not None else ceiling
    return limits


def _risk_to_json(limits: Mapping[str, Decimal]) -> dict[str, str]:
    return {key: str(limits[key]) for key in RISK_CEILINGS}


def _read_persisted_risk(path: Path) -> dict[str, Any] | None:
    """Return the raw persisted ``risk`` object from the settings file, if any."""
    if not path.exists():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    stored = raw.get(RISK_SETTINGS_KEY) if isinstance(raw, dict) else None
    return stored if isinstance(stored, dict) else None


class RiskPersistError(Exception):
    """Raised when Risk_Limits cannot be written without clobbering the settings file."""


def _persist_risk(path: Path, limits: Mapping[str, Decimal]) -> None:
    """Write Risk_Limits without clobbering other settings or persisting secret keys."""
    def update(raw: dict[str, Any]) -> dict[str, Any]:
        _validate_for_mutation(raw)
        data = {k: v for k, v in raw.items() if k not in _SECRET_KEYS}
        data[RISK_SETTINGS_KEY] = _risk_to_json(limits)
        return data

    try:
        mutate_settings(path, update)
    except SettingsPersistError:
        raise RiskPersistError("risk_persist_failed") from None


def _persist_connector_settings(path: Path, updated: dict[str, Any]) -> None:
    """Preserve the latest risk object inside the same read/modify/write lock."""
    def update(raw: dict[str, Any]) -> dict[str, Any]:
        _validate_for_mutation(raw)
        persisted_risk = raw.get(RISK_SETTINGS_KEY)
        if isinstance(persisted_risk, dict):
            updated[RISK_SETTINGS_KEY] = persisted_risk
        return updated

    mutate_settings(path, update)


# Initial watchlist entries before the operator adds or removes instruments.
WATCHLIST: tuple[tuple[str, str], ...] = (("XAU/USD", "synthetic"), ("BTC/USDT", "binance"))
_WATCHLIST_QUOTE_FIELDS = ("price", "bid", "ask", "timestamp_utc", "source", "provenance", "synthetic")

QuoteReader = Callable[[str], Mapping[str, Any]]


def watchlist_entry(symbol: str, kind: str, readers: Mapping[str, QuoteReader]) -> dict[str, Any]:
    """Build one Watchlist entry by reading a quote with the reader for ``kind``.

    On success the quote fields are copied verbatim (missing bid/ask stay None).
    On any failure the entry carries ``status: "unavailable"`` and an error code
    only: ``ccxt_unavailable`` when the dependency cannot be imported, otherwise
    ``quote_unavailable``. No price fields and no exception text are returned.
    """
    base: dict[str, Any] = {"symbol": symbol, "source_kind": kind}
    reader = readers.get(kind)
    error = "quote_unavailable"
    quote: Any = None
    if reader is not None:
        try:
            quote = reader(symbol)
        except ImportError:
            error = "ccxt_unavailable"
        except Exception:  # noqa: BLE001 - message may contain URLs; never surface it
            quote = None
    if not isinstance(quote, Mapping) or quote.get("price") is None:
        return {**base, "status": "unavailable", "error": error}
    return {**base, "status": "ok", **{key: quote.get(key) for key in _WATCHLIST_QUOTE_FIELDS}}


def build_watchlist(readers: Mapping[str, QuoteReader]) -> dict[str, Any]:
    """Return the Watchlist payload with one entry per allowlisted instrument."""
    return {
        "instruments": [watchlist_entry(symbol, kind, readers) for symbol, kind in WATCHLIST],
        "observed_utc": datetime.now(timezone.utc).isoformat(),
    }


def mount_trading(
    app: FastAPI,
    workspace: Path,
    *,
    session_secrets: dict[str, str] | None = None,
) -> None:
    db_path = workspace / "paper_trading.sqlite3"
    settings_path = workspace / "trading_settings.json"
    secrets: dict[str, str] = session_secrets if session_secrets is not None else {}
    _load_operational_settings(settings_path)
    legacy_migrated = _strip_legacy_plaintext_secrets(settings_path)
    risk = load_risk(_load_operational_settings(settings_path))
    engine = PaperTradingEngine(
        db_path=db_path,
        config=EngineConfig(allow_short=False, **{key: risk[key] for key in _ENGINE_RISK_KEYS}),
    )

    step_lock = Lock()
    stop_pending = False
    stop_task: Task[JSONResponse] | None = None
    ai_work = workspace / "trading_ai_single_attempt"

    def ai_budget_used() -> bool:
        database = workspace / "jobs.sqlite"
        return database.exists() and bool(accounting_history(database, ai_work.name))

    @app.get("/api/trading/summary")
    async def trading_summary() -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        return JSONResponse(engine.get_summary())

    @app.post("/api/trading/mode")
    async def set_mode(body: ModeUpdate) -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        return JSONResponse(engine.set_operating_mode(body.mode))

    @app.post("/api/trading/signal")
    async def submit_signal(body: SignalRequest) -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        if body.symbol.upper().startswith("MT5:"):
            return JSONResponse({"error": "monitoring_only_instrument"}, status_code=400)
        try:
            price, qty = Decimal(body.price), Decimal(body.qty)
            if not all(value.is_finite() and value > 0 for value in (price, qty)):
                raise ValueError()
        except (InvalidOperation, ValueError):
            return JSONResponse({"error": "invalid_price_or_quantity"}, status_code=400)
        res = engine.submit_signal(
            symbol=body.symbol,
            decision=body.decision,
            price=price,
            qty=qty,
            strategy=body.strategy,
            reason=body.reason,
            client_order_id=body.client_order_id,
        )
        return JSONResponse({"result": res, "summary": engine.get_summary()})

    @app.post("/api/trading/approve")
    async def approve_order(body: ApproveRequest) -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        try:
            price = Decimal(body.current_price) if body.current_price else None
            if price is not None and (not price.is_finite() or price <= 0):
                raise ValueError()
        except (InvalidOperation, ValueError):
            return JSONResponse({"error": "invalid_market_price"}, status_code=400)
        res = engine.approve_order(body.order_id, current_price=price)
        return JSONResponse({"result": res, "summary": engine.get_summary()})

    @app.post("/api/trading/positions/{position_id}/close")
    async def close_position(position_id: str) -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        result = engine.close_position(position_id)
        return JSONResponse({"result": result, "summary": engine.get_summary()})

    async def finish_emergency_stop() -> JSONResponse:
        nonlocal stop_pending
        try:
            summary = await to_thread(runner.emergency_stop)
            if summary.get("emergency_stopped") is not True:
                raise ValueError("emergency stop not confirmed")
        except Exception:
            # Do not permit mutation or clearing after a failed durable stop.
            # Another explicit stop request may retry; no automatic retry.
            return JSONResponse({"error": "emergency_stop_failed"}, status_code=500)
        stop_pending = False
        return JSONResponse(summary)

    @app.post("/api/trading/emergency-stop")
    async def emergency_stop() -> JSONResponse:
        nonlocal stop_pending, stop_task
        if stop_task is None or stop_task.done():
            stop_pending = True
            stop_task = create_task(finish_emergency_stop())
        # A cancelled HTTP waiter must not cancel a stop already submitted.
        return await shield(stop_task)

    @app.post("/api/trading/reset")
    async def reset_account(body: ResetRequest) -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        if step_lock.locked() or runner.status()["state"] != "stopped":
            return JSONResponse({"error": "runner_busy"}, status_code=409)
        try:
            return JSONResponse(engine.reset_account(Decimal(body.starting_balance)))
        except (InvalidOperation, ValueError):
            return JSONResponse({"error": "invalid_starting_balance"}, status_code=400)

    @app.get("/api/trading/connectors")
    def list_connectors() -> JSONResponse:
        s = _load_operational_settings(settings_path)
        connectors = [
            PaperConnector(starting_balance=Decimal(s.get("starting_balance", "10000.00"))).status().to_dict(),
            MT5Connector(
                login=s.get("mt5_login", ""),
                server=s.get("mt5_server", ""),
                password=secrets.get("mt5_password", ""),
            ).status().to_dict(),
            CCXTConnector(
                exchange_id=s.get("ccxt_exchange", "binance"),
                api_key=secrets.get("ccxt_api_key", ""),
                api_secret=secrets.get("ccxt_api_secret", ""),
                testnet=bool(s.get("ccxt_testnet", True)),
            ).status().to_dict(),
            SolanaRPCConnector(
                rpc_url=s.get("solana_rpc_url", "https://api.mainnet-beta.solana.com"),
                wallet_address=s.get("solana_wallet", ""),
            ).status().to_dict(),
        ]
        return JSONResponse({"connectors": connectors})

    @app.get("/api/trading/settings")
    async def get_settings() -> JSONResponse:
        data = _redact_settings(_load_operational_settings(settings_path), secrets)
        data["storage_mode"] = "session-memory-only"
        data["restart_credentials_required"] = not any(bool(secrets.get(k)) for k in _SECRET_KEYS)
        data["legacy_plaintext_migrated"] = legacy_migrated
        return JSONResponse(data)

    @app.post("/api/trading/settings")
    async def save_settings(body: SettingsUpdate) -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        try:
            ai_url = validate_ai_base_url(body.ai_base_url, allow_empty=True)
            sol_url = _validate_http_url(body.solana_rpc_url, allow_empty=True)
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"status": "error", "error": str(exc)})

        updated = body.model_dump()
        updated["ai_base_url"] = ai_url or "http://localhost:20128/v1"
        updated["solana_rpc_url"] = sol_url or "https://api.mainnet-beta.solana.com"

        # Keep secrets out of the serialized object. Update memory only after disk commits.
        supplied = {key: updated.pop(key, "") for key in _SECRET_KEYS}
        try:
            _validate_operational_settings(updated)
        except ValueError:
            return JSONResponse(status_code=400, content={"status": "error", "error": "invalid_settings_fields"})
        try:
            _persist_connector_settings(settings_path, updated)
        except SettingsPersistError:
            return JSONResponse(status_code=500, content={"status": "error", "error": "settings_persist_failed"})

        for secret_key, val in supplied.items():
            if val and val != "***":
                secrets[secret_key] = val
                if secret_key == "ai_api_key":
                    secrets["gateway"] = val
            elif val == "":
                secrets.pop(secret_key, None)
                if secret_key == "ai_api_key":
                    secrets.pop("gateway", None)

        data = _redact_settings(updated, secrets)
        data["storage_mode"] = "session-memory-only"
        data["restart_credentials_required"] = not any(bool(secrets.get(k)) for k in _SECRET_KEYS)
        return JSONResponse(data)

    @app.post("/api/trading/credentials/disconnect")
    async def disconnect_credentials() -> JSONResponse:
        # Revocation is protective: keep it available during pending/failed stop.
        # It removes session values only; it must not persist settings or clear the gate.
        for secret_key in _SECRET_KEYS:
            secrets.pop(secret_key, None)
        secrets.pop("gateway", None)
        return JSONResponse({"status": "disconnected", "storage_mode": "session-memory-only"})

    @app.post("/api/trading/emergency-stop/clear")
    async def clear_emergency_stop() -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        if step_lock.locked():
            return JSONResponse({"error": "ai_step_in_progress"}, status_code=409)
        if not runner.status()["termination_confirmed"]:
            return JSONResponse({"error": "runner_busy"}, status_code=409)
        return JSONResponse(engine.clear_emergency_stop())

    @app.post("/api/trading/tick")
    async def market_tick(body: TickRequest) -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        try:
            p = Decimal(body.price)
            engine.mark_to_market(body.symbol, p)
        except (InvalidOperation, ValueError):
            return JSONResponse({"error": "invalid_market_price"}, status_code=400)
        exits = engine.check_protective_exits(body.symbol, p)
        return JSONResponse({"status": "ok", "protective_exits": exits, "summary": engine.get_summary()})

    def gateway_state():
        broker = getattr(app.state.jobs, "external_broker", None) if hasattr(app.state, "jobs") else None
        external = bool(getattr(app.state, "external_authorized", False))
        profile = next((p for p in broker.registry.providers.values() if p.enabled), None) if broker else None
        model = profile.default_model if profile else None
        has_credential = bool(profile and broker.has_authorized_credential(profile.id))
        configured = bool(profile and (profile.id, model) in broker.routes and not profile.models_path)
        price = profile.models.get(model) if configured else None
        free = bool(price and price.tier == "free")
        status = {
            "connected": external and configured and has_credential,
            "external_authorized": external,
            "has_gateway_secret": has_credential,
            "gateway_url": profile.api_base_url if profile else None,
            "combo": model,
            "free_only": free,
            "storage_mode": "session-memory-only",
        }
        return status, broker, profile

    def advise(symbol: str, price: str, source: str):
        status, broker, profile = gateway_state()
        if not status["connected"] or not status["free_only"]:
            return {"status": "unavailable", "error": "free_gateway_not_ready"}
        cfg = _build_session_cfg(broker, profile)
        cfg.update(request_budget=1, provider_request_budget=1, cost_budget=0, paid_authorized=False)
        return request_ai_trading_decision(
            broker=broker, provider_id=profile.id, model=profile.default_model,
            work_dir=ai_work,
            symbol=symbol, price=price, market_summary={"source": source}, session_cfg=cfg,
        )

    @app.get("/api/trading/ai-status")
    async def ai_status() -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        status, _, _ = gateway_state()
        status["last_ai_step"] = engine.latest_ai_step()
        status["attempt_available"] = status["connected"] and status["free_only"] and not ai_budget_used()
        return JSONResponse(status)

    @app.post("/api/trading/ai-analyze")
    async def ai_analyze(body: AIAnalyzeRequest) -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        if body.symbol != "XAU/USD" or body.source != "synthetic-fixture" or body.price not in {"2645.00", "2650.00", "2655.00"}:
            return JSONResponse({"error": "synthetic_fixture_required"}, status_code=400)
        async with step_lock:
            if stop_pending:
                return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
            if ai_budget_used():
                return JSONResponse({"error": "request_budget_exhausted"}, status_code=409)
            return JSONResponse(await to_thread(advise, body.symbol, body.price, body.source))

    @app.get("/api/trading/market-quote/binance")
    def binance_quote(testnet: bool = False):
        try:
            return fetch_ccxt_public_quote("binance", "BTC/USDT", testnet=testnet)
        except Exception:
            return JSONResponse({"error": "binance_public_quote_unavailable"}, status_code=503)

    @app.get("/api/trading/market-bar/binance")
    def binance_bar():
        try:
            return fetch_binance_last_closed_bar()
        except Exception:
            return JSONResponse({"error": "binance_public_bar_unavailable"}, status_code=503)

    @app.get("/api/trading/market-quote/mt5")
    def mt5_quote():
        s = _load_operational_settings(settings_path)
        connector = MT5Connector(login=s.get("mt5_login", ""), server=s.get("mt5_server", ""),
                                 password=secrets.get("mt5_password", ""))
        try:
            return fetch_mt5_demo_quote(connector, "XAU/USD")
        except Exception:
            return JSONResponse({"error": "mt5_demo_quote_unavailable"}, status_code=503)

    synthetic_adapter = SyntheticMarketAdapter()
    runner = AutonomousStrategyRunner(
        engine,
        synthetic_adapter.fetch_quote,
        config=RunnerConfig(**{key: risk[key] for key in _RUNNER_RISK_KEYS}),
    )

    def current_risk() -> dict[str, Decimal]:
        with runner._lock:
            return {
                **{key: getattr(engine.config, key) for key in _ENGINE_RISK_KEYS},
                **{key: getattr(runner.config, key) for key in _RUNNER_RISK_KEYS},
            }

    def risk_payload() -> dict[str, Any]:
        return {
            "limits": _risk_to_json(current_risk()),
            "ceilings": _risk_to_json(RISK_CEILINGS),
            "fee_bps": str(engine.config.fee_bps),
            "slippage_bps": str(engine.config.slippage_bps),
            "allow_short": False,
            "editable": "tighten-only",
        }

    @app.get("/api/trading/risk")
    async def get_risk() -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        return JSONResponse(risk_payload())

    @app.post("/api/trading/risk")
    async def update_risk(request: Request) -> JSONResponse:
        # Parsed manually (no pydantic coercion): every invalid shape, key or value
        # is the single fail-closed code risk_limit_out_of_bounds.
        try:
            body = json.loads(await request.body())
        except (ValueError, UnicodeDecodeError):
            body = None
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        # Values must be JSON strings so a float literal can never be silently rounded.
        if not isinstance(body, dict) or not body or not all(isinstance(v, str) for v in body.values()):
            return JSONResponse({"error": "risk_limit_out_of_bounds"}, status_code=400)
        try:
            accepted = clamp_risk(body, current_risk())
        except ValueError:
            return JSONResponse({"error": "risk_limit_out_of_bounds"}, status_code=400)
        # Persist first; memory changes only after the file write succeeded, so a
        # failed write leaves both disk and the mounted configs untouched.
        try:
            _persist_risk(settings_path, accepted)
        except RiskPersistError:
            return JSONResponse({"error": "risk_persist_failed"}, status_code=500)
        # Applied as one unit under the runner lock. The handler runs on the event
        # loop, so no other route interleaves; allow_short is never touched.
        with runner._lock:
            for key in _ENGINE_RISK_KEYS:
                setattr(engine.config, key, accepted[key])
            for key in _RUNNER_RISK_KEYS:
                setattr(runner.config, key, accepted[key])
        return JSONResponse(risk_payload())

    # Watchlist-owned synthetic adapter: polling it never advances the runner feed.
    watchlist_adapter = SyntheticMarketAdapter()
    watchlist_lock = ThreadLock()

    def watchlist_synthetic(symbol: str) -> Mapping[str, Any]:
        with watchlist_lock:
            return watchlist_adapter.fetch_quote(symbol)

    watchlist_readers: dict[str, QuoteReader] = {
        "synthetic": watchlist_synthetic,
        "binance": lambda symbol: fetch_ccxt_public_quote("binance", symbol, testnet=False),
    }

    catalog_lock = ThreadLock()
    binance_cache: dict[str, tuple[int, ...]] = {}
    catalog_until = 0.0
    binance_exchange = None

    def binance_catalog() -> dict[str, tuple[int, ...]]:
        nonlocal binance_cache, catalog_until, binance_exchange
        with catalog_lock:
            if monotonic() >= catalog_until:
                try:
                    binance_exchange = _ccxt_public_exchange("binance", False)
                    binance_cache = binance_spot_catalog(binance_exchange)
                except Exception:
                    binance_exchange = None
                    binance_cache = {}
                    catalog_until = monotonic() + 10
                else:
                    catalog_until = monotonic() + 120
            return binance_cache

    def listed_binance_quote(symbol: str) -> Mapping[str, Any]:
        with catalog_lock:
            if binance_exchange is None or symbol not in binance_cache:
                raise ValueError("Binance instrument unavailable")
            return fetch_ccxt_public_quote("binance", symbol, testnet=False, exchange=binance_exchange)

    def demo_connector() -> MT5Connector:
        settings = _load_operational_settings(settings_path)
        return MT5Connector(login=settings.get("mt5_login", ""), server=settings.get("mt5_server", ""),
                            password=secrets.get("mt5_password", ""))

    app.state.mt5_demo_connector = demo_connector

    def search_catalog(query: str) -> dict[str, Any]:
        exchange = binance_catalog()
        try:
            broker = mt5_demo_catalog(demo_connector())
        except Exception:
            broker = ()
        rows = [
            {"symbol": symbol, "source_kind": kind, "timeframes": list(frames)}
            for kind, entries in (("synthetic", {"XAU/USD": (1, 5, 15)}),
                                  ("binance", exchange), ("mt5", {f"MT5:{s}": MT5_TIMEFRAMES for s in broker}))
            for symbol, frames in entries.items() if query in symbol.upper().replace("/", "")
        ]
        return {"matches": sorted(rows, key=lambda row: row["symbol"])[:24],
                "catalog_available": {"binance": bool(exchange), "mt5": bool(broker)}}

    @app.get("/api/trading/watchlist")
    async def trading_watchlist(q: str | None = None, symbols: str | None = None) -> JSONResponse:
        if q is not None:
            if symbols is not None or not 1 <= len(q.strip()) <= 32:
                return JSONResponse({"error": "invalid_watchlist_request"}, status_code=400)
            return JSONResponse(await to_thread(search_catalog, q.strip().upper().replace("/", "")))
        if symbols is None:
            result = await to_thread(build_watchlist, watchlist_readers)
            for entry in result["instruments"]:
                if entry["source_kind"] == "binance" and entry["status"] == "ok":
                    exchange = await to_thread(binance_catalog)
                    entry["timeframes"] = list(exchange.get(entry["symbol"], (1,)))
            return JSONResponse(result)
        selected = symbols.split(",") if symbols else []
        if len(selected) > 6 or len(set(selected)) != len(selected) or any(
                symbol != "XAU/USD" and not _BINANCE_SYMBOL.fullmatch(symbol)
                and not (symbol.startswith("MT5:") and _MT5_SYMBOL.fullmatch(symbol[4:])) for symbol in selected):
            return JSONResponse({"error": "invalid_watchlist_request"}, status_code=400)
        exchange = await to_thread(binance_catalog) if any(
            _BINANCE_SYMBOL.fullmatch(symbol) for symbol in selected) else {}
        readers = {**watchlist_readers, "binance": listed_binance_quote,
                   "mt5": lambda symbol: fetch_mt5_demo_quote(demo_connector(), symbol[4:])}

        def read(symbol: str) -> dict[str, Any]:
            if symbol == "XAU/USD":
                kind, frames = "synthetic", (1, 5, 15)
            elif symbol.startswith("MT5:"):
                kind, frames = "mt5", MT5_TIMEFRAMES
            else:
                kind, frames = "binance", exchange.get(symbol, ())
                if symbol not in exchange and symbol != "BTC/USDT":
                    return {**watchlist_entry(symbol, kind, {}), "timeframes": []}
                if symbol == "BTC/USDT" and not frames:
                    frames = (1,)
            return {**watchlist_entry(symbol, kind, readers), "timeframes": list(frames)}

        rows = await gather(*(to_thread(read, symbol) for symbol in selected))
        return JSONResponse({"instruments": rows, "observed_utc": datetime.now(timezone.utc).isoformat()})

    @app.get("/api/trading/autonomous/status")
    async def autonomous_status() -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        return JSONResponse({**runner.status(), "feed_source": "synthetic"})

    @app.post("/api/trading/autonomous/start")
    async def autonomous_start(body: RunnerStartRequest) -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        try:
            qty = Decimal(body.qty)
            if not qty.is_finite() or qty <= 0:
                raise ValueError()
        except (InvalidOperation, ValueError):
            return JSONResponse({"error": "invalid_quantity"}, status_code=400)
        if step_lock.locked() or runner.status()["state"] != "stopped":
            return JSONResponse({"error": "runner_busy"}, status_code=409)
        if engine.get_summary()["emergency_stopped"]:
            return JSONResponse({"error": "emergency_stop_active"}, status_code=409)
        if body.decision_mode == "ai":
            if body.feed_source != "synthetic" or body.symbol != "XAU/USD" or body.strategy != "S2":
                return JSONResponse({"error": "ai_requires_synthetic_xauusd"}, status_code=400)
            async with step_lock:
                if stop_pending:
                    return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
                if ai_budget_used():
                    return JSONResponse({"error": "request_budget_exhausted"}, status_code=409)
                status, _, _ = gateway_state()
                if not status["connected"] or not status["free_only"]:
                    return JSONResponse({"error": "free_gateway_not_ready"}, status_code=409)
                prior_mode = engine.get_summary()["operating_mode"]
                engine.set_operating_mode("autonomous")
                try:
                    step = await to_thread(
                        runner.step_once, symbol=body.symbol, qty=qty,
                        advisor=lambda obs: advise(body.symbol, str(obs["price"]), str(obs["source"])),
                    )
                finally:
                    summary = engine.get_summary()
                    if not summary["emergency_stopped"] and summary["operating_mode"] == "autonomous":
                        engine.set_operating_mode(prior_mode)
                return JSONResponse({"step": step, "runner": runner.status()})
        if body.feed_source != "synthetic":
            return JSONResponse({"error": "forward_paper_not_admitted"}, status_code=409)
        if body.symbol != "XAU/USD":
            return JSONResponse({"error": "runner_requires_synthetic_xauusd"}, status_code=400)
        outcome = runner.start(symbol=body.symbol, strategy=body.strategy, qty=qty)
        if outcome["state"] != "running":
            if outcome["tick_budget_exhausted"]:
                error = "runner_tick_budget_exhausted"
            elif engine.get_summary()["emergency_stopped"]:
                error = "emergency_stop_active"
            else:
                error = "runner_busy"
            return JSONResponse({"error": error}, status_code=409)
        return JSONResponse(outcome)

    @app.post("/api/trading/autonomous/pause")
    async def autonomous_pause() -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        return JSONResponse(runner.pause())

    @app.post("/api/trading/autonomous/resume")
    async def autonomous_resume() -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        return JSONResponse(runner.resume())

    @app.post("/api/trading/autonomous/stop")
    async def autonomous_stop() -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        return JSONResponse(await to_thread(runner.stop))

    @app.post("/api/trading/autonomous/step")
    async def autonomous_step() -> JSONResponse:
        if stop_pending:
            return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
        if step_lock.locked() or runner.status()["state"] != "stopped":
            return JSONResponse({"error": "runner_busy"}, status_code=409)
        if engine.get_summary()["emergency_stopped"]:
            return JSONResponse({"error": "emergency_stop_active"}, status_code=409)
        async with step_lock:
            if stop_pending:
                return JSONResponse({"error": "emergency_stop_pending"}, status_code=409)
            rec = await to_thread(runner.step_once, symbol="XAU/USD")
        return JSONResponse({"step": rec, "runner": runner.status(), "summary": engine.get_summary()})
