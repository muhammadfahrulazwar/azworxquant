"""FastAPI routes for Trading Gateway, Paper Engine, Settings, and Autonomous Workflow."""

from __future__ import annotations

from asyncio import Lock, to_thread
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
from typing import Any, Literal

from urllib.parse import urlparse
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from azworxquant.v6.autonomous_runner import AutonomousStrategyRunner, RunnerConfig
from azworxquant.v6.paper_engine import EngineConfig, OperatingMode, PaperTradingEngine
from azworxquant.v6.terminal_broker import accounting_history
from azworxquant.v6.trading_ai import _build_session_cfg, request_ai_trading_decision
from azworxquant.v6.trading_gateway import (
    CCXTConnector,
    MT5Connector,
    PaperConnector,
    SolanaRPCConnector,
    SyntheticMarketAdapter,
    fetch_binance_last_closed_bar,
    fetch_ccxt_public_quote,
    fetch_mt5_demo_quote,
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


def _validate_http_url(url: str, *, allow_empty: bool = False) -> str:
    val = (url or "").strip()
    if not val:
        if allow_empty:
            return ""
        raise ValueError("URL cannot be empty")
    parsed = urlparse(val)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Invalid HTTP(S) URL: {val}")
    return val


def _strip_legacy_plaintext_secrets(path: Path) -> bool:
    """Detect and safely remove legacy plaintext secrets from trading_settings.json without logging values."""
    if not path.exists():
        return False
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return False
    if not isinstance(raw, dict):
        return False
    had_secrets = any(bool(raw.get(k)) for k in _SECRET_KEYS)
    if had_secrets:
        cleaned = {k: v for k, v in raw.items() if k not in _SECRET_KEYS}
        path.write_text(json.dumps(cleaned, indent=2), encoding="utf-8")
    return had_secrets


def _load_settings(path: Path) -> dict[str, Any]:
    _strip_legacy_plaintext_secrets(path)
    defaults = SettingsUpdate().model_dump()
    for k in _SECRET_KEYS:
        defaults.pop(k, None)
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                for k in _SECRET_KEYS:
                    loaded.pop(k, None)
                defaults.update(loaded)
        except Exception:
            pass
    return defaults


def _redact_settings(raw: dict[str, Any], session_secrets: dict[str, str] | None = None) -> dict[str, Any]:
    safe = dict(raw)
    secrets = session_secrets or {}
    for secret_key in _SECRET_KEYS:
        has_val = bool(secrets.get(secret_key, ""))
        safe[secret_key] = "***" if has_val else ""
        safe[f"has_{secret_key}"] = has_val
    return safe


def mount_trading(
    app: FastAPI,
    workspace: Path,
    *,
    session_secrets: dict[str, str] | None = None,
) -> None:
    db_path = workspace / "paper_trading.sqlite3"
    settings_path = workspace / "trading_settings.json"
    secrets: dict[str, str] = session_secrets if session_secrets is not None else {}
    legacy_migrated = _strip_legacy_plaintext_secrets(settings_path)
    engine = PaperTradingEngine(db_path=db_path, config=EngineConfig(allow_short=False))

    step_lock = Lock()
    ai_work = workspace / "trading_ai_single_attempt"

    def ai_budget_used() -> bool:
        database = workspace / "jobs.sqlite"
        return database.exists() and bool(accounting_history(database, ai_work.name))

    @app.get("/api/trading/summary")
    async def trading_summary() -> JSONResponse:
        return JSONResponse(engine.get_summary())

    @app.post("/api/trading/mode")
    async def set_mode(body: ModeUpdate) -> JSONResponse:
        return JSONResponse(engine.set_operating_mode(body.mode))

    @app.post("/api/trading/signal")
    async def submit_signal(body: SignalRequest) -> JSONResponse:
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
        result = engine.close_position(position_id)
        return JSONResponse({"result": result, "summary": engine.get_summary()})

    @app.post("/api/trading/emergency-stop")
    async def emergency_stop() -> JSONResponse:
        summary = engine.emergency_stop()
        await to_thread(runner.stop)
        return JSONResponse(summary)

    @app.post("/api/trading/reset")
    async def reset_account(body: ResetRequest) -> JSONResponse:
        if step_lock.locked() or runner.status()["state"] != "stopped":
            return JSONResponse({"error": "runner_busy"}, status_code=409)
        try:
            return JSONResponse(engine.reset_account(Decimal(body.starting_balance)))
        except (InvalidOperation, ValueError):
            return JSONResponse({"error": "invalid_starting_balance"}, status_code=400)

    @app.get("/api/trading/connectors")
    def list_connectors() -> JSONResponse:
        s = _load_settings(settings_path)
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
        data = _redact_settings(_load_settings(settings_path), secrets)
        data["storage_mode"] = "session-memory-only"
        data["restart_credentials_required"] = not any(bool(secrets.get(k)) for k in _SECRET_KEYS)
        data["legacy_plaintext_migrated"] = legacy_migrated
        return JSONResponse(data)

    @app.post("/api/trading/settings")
    async def save_settings(body: SettingsUpdate) -> JSONResponse:
        try:
            ai_url = _validate_http_url(body.ai_base_url, allow_empty=True)
            sol_url = _validate_http_url(body.solana_rpc_url, allow_empty=True)
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"status": "error", "error": str(exc)})

        updated = body.model_dump()
        updated["ai_base_url"] = ai_url or "http://localhost:20128/v1"
        updated["solana_rpc_url"] = sol_url or "https://api.mainnet-beta.solana.com"

        # Store secrets in session memory only; never persist to disk
        for secret_key in _SECRET_KEYS:
            val = updated.pop(secret_key, "")
            if val and val != "***":
                secrets[secret_key] = val
                if secret_key == "ai_api_key":
                    secrets["gateway"] = val
            elif val == "":
                secrets.pop(secret_key, None)
                if secret_key == "ai_api_key":
                    secrets.pop("gateway", None)

        settings_path.parent.mkdir(parents=True, exist_ok=True)
        settings_path.write_text(json.dumps(updated, indent=2), encoding="utf-8")
        data = _redact_settings(updated, secrets)
        data["storage_mode"] = "session-memory-only"
        data["restart_credentials_required"] = not any(bool(secrets.get(k)) for k in _SECRET_KEYS)
        return JSONResponse(data)

    @app.post("/api/trading/credentials/disconnect")
    async def disconnect_credentials() -> JSONResponse:
        for secret_key in _SECRET_KEYS:
            secrets.pop(secret_key, None)
        secrets.pop("gateway", None)
        return JSONResponse({"status": "disconnected", "storage_mode": "session-memory-only"})

    @app.post("/api/trading/emergency-stop/clear")
    async def clear_emergency_stop() -> JSONResponse:
        if step_lock.locked():
            return JSONResponse({"error": "ai_step_in_progress"}, status_code=409)
        return JSONResponse(engine.clear_emergency_stop())

    @app.post("/api/trading/tick")
    async def market_tick(body: TickRequest) -> JSONResponse:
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
        status, _, _ = gateway_state()
        status["last_ai_step"] = engine.latest_ai_step()
        status["attempt_available"] = status["connected"] and status["free_only"] and not ai_budget_used()
        return JSONResponse(status)

    @app.post("/api/trading/ai-analyze")
    async def ai_analyze(body: AIAnalyzeRequest) -> JSONResponse:
        if body.symbol != "XAU/USD" or body.source != "synthetic-fixture" or body.price not in {"2645.00", "2650.00", "2655.00"}:
            return JSONResponse({"error": "synthetic_fixture_required"}, status_code=400)
        async with step_lock:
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
        s = _load_settings(settings_path)
        connector = MT5Connector(login=s.get("mt5_login", ""), server=s.get("mt5_server", ""),
                                 password=secrets.get("mt5_password", ""))
        try:
            return fetch_mt5_demo_quote(connector, "XAU/USD")
        except Exception:
            return JSONResponse({"error": "mt5_demo_quote_unavailable"}, status_code=503)

    synthetic_adapter = SyntheticMarketAdapter()
    runner = AutonomousStrategyRunner(engine, synthetic_adapter.fetch_quote, config=RunnerConfig())

    @app.get("/api/trading/autonomous/status")
    async def autonomous_status() -> JSONResponse:
        return JSONResponse({**runner.status(), "feed_source": "synthetic"})

    @app.post("/api/trading/autonomous/start")
    async def autonomous_start(body: RunnerStartRequest) -> JSONResponse:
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
        return JSONResponse(runner.start(symbol=body.symbol, strategy=body.strategy, qty=qty))

    @app.post("/api/trading/autonomous/pause")
    async def autonomous_pause() -> JSONResponse:
        return JSONResponse(runner.pause())

    @app.post("/api/trading/autonomous/resume")
    async def autonomous_resume() -> JSONResponse:
        return JSONResponse(runner.resume())

    @app.post("/api/trading/autonomous/stop")
    async def autonomous_stop() -> JSONResponse:
        return JSONResponse(runner.stop())

    @app.post("/api/trading/autonomous/step")
    async def autonomous_step() -> JSONResponse:
        if step_lock.locked() or runner.status()["state"] != "stopped":
            return JSONResponse({"error": "runner_busy"}, status_code=409)
        async with step_lock:
            rec = await to_thread(runner.step_once)
        return JSONResponse({"step": rec, "runner": runner.status(), "summary": engine.get_summary()})
