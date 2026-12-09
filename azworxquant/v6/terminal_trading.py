"""FastAPI routes for Trading Gateway, Paper Engine, Settings, and Autonomous Workflow."""

from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from azworxquant.v6.paper_engine import EngineConfig, OperatingMode, PaperTradingEngine
from azworxquant.v6.trading_gateway import (
    CCXTConnector,
    MT5Connector,
    PaperConnector,
    SolanaRPCConnector,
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


def _load_settings(path: Path) -> dict[str, Any]:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return SettingsUpdate().model_dump()


def _redact_settings(raw: dict[str, Any]) -> dict[str, Any]:
    safe = dict(raw)
    for secret_key in ("ai_api_key", "mt5_password", "ccxt_api_key", "ccxt_api_secret"):
        val = safe.get(secret_key, "")
        safe[secret_key] = "***" if val else ""
    return safe


def mount_trading(app: FastAPI, workspace: Path) -> None:
    db_path = workspace / "paper_trading.sqlite3"
    settings_path = workspace / "trading_settings.json"
    engine = PaperTradingEngine(db_path=db_path, config=EngineConfig())

    @app.get("/api/trading/summary")
    async def trading_summary() -> JSONResponse:
        return JSONResponse(engine.get_summary())

    @app.post("/api/trading/mode")
    async def set_mode(body: ModeUpdate) -> JSONResponse:
        return JSONResponse(engine.set_operating_mode(body.mode))

    @app.post("/api/trading/signal")
    async def submit_signal(body: SignalRequest) -> JSONResponse:
        res = engine.submit_signal(
            symbol=body.symbol,
            decision=body.decision,
            price=Decimal(body.price),
            qty=Decimal(body.qty),
            strategy=body.strategy,
            reason=body.reason,
            client_order_id=body.client_order_id,
        )
        return JSONResponse({"result": res, "summary": engine.get_summary()})

    @app.post("/api/trading/approve")
    async def approve_order(body: ApproveRequest) -> JSONResponse:
        price = Decimal(body.current_price) if body.current_price else None
        res = engine.approve_order(body.order_id, current_price=price)
        return JSONResponse({"result": res, "summary": engine.get_summary()})

    @app.post("/api/trading/emergency-stop")
    async def emergency_stop() -> JSONResponse:
        return JSONResponse(engine.emergency_stop())

    @app.post("/api/trading/reset")
    async def reset_account(body: ResetRequest) -> JSONResponse:
        return JSONResponse(engine.reset_account(Decimal(body.starting_balance)))

    @app.get("/api/trading/connectors")
    async def list_connectors() -> JSONResponse:
        s = _load_settings(settings_path)
        connectors = [
            PaperConnector(starting_balance=Decimal(s.get("starting_balance", "10000.00"))).status().to_dict(),
            MT5Connector(
                login=s.get("mt5_login", ""),
                server=s.get("mt5_server", ""),
                password=s.get("mt5_password", ""),
            ).status().to_dict(),
            CCXTConnector(
                exchange_id=s.get("ccxt_exchange", "binance"),
                api_key=s.get("ccxt_api_key", ""),
                api_secret=s.get("ccxt_api_secret", ""),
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
        return JSONResponse(_redact_settings(_load_settings(settings_path)))

    @app.post("/api/trading/settings")
    async def save_settings(body: SettingsUpdate) -> JSONResponse:
        existing = _load_settings(settings_path)
        updated = body.model_dump()
        # Preserve existing secrets if UI sends "***"
        for secret_key in ("ai_api_key", "mt5_password", "ccxt_api_key", "ccxt_api_secret"):
            if updated.get(secret_key) == "***":
                updated[secret_key] = existing.get(secret_key, "")
        settings_path.parent.mkdir(parents=True, exist_ok=True)
        settings_path.write_text(json.dumps(updated, indent=2), encoding="utf-8")
        return JSONResponse({"status": "saved", "settings": _redact_settings(updated)})
