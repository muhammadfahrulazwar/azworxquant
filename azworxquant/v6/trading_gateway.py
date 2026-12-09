"""Modular Trading Gateway: broker/exchange connectors and market data adapters.

Supports:
- Built-in Paper Trading account (always available)
- MetaTrader 5 (Forex & XAU/USD, demo/read-only)
- CCXT-compatible exchanges (Binance, Bybit, OKX; testnet/read-only)
- Solana public RPC wallet monitoring (no private keys or seed phrases)

Live real-money execution is disabled and fail-closed.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
import json
from typing import Any, Literal
import urllib.request
import urllib.error

OperatingMode = Literal["manual", "semi-auto", "autonomous"]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class ConnectorCapabilities:
    historical_candles: bool = False
    realtime_quotes: bool = False
    bid_ask_spread: bool = False
    paper_execution: bool = False
    demo_execution: bool = False
    live_execution: bool = False  # Always False in V6 MVP (fail-closed)
    short_selling: bool = False
    wallet_monitoring: bool = False


@dataclass
class ConnectorStatus:
    connector_id: str
    name: str
    kind: Literal["paper", "mt5", "ccxt", "solana"]
    connected: bool
    mode: Literal["paper", "demo", "testnet", "read-only", "unavailable"]
    status_text: str
    capabilities: ConnectorCapabilities
    account_summary: dict[str, Any] = field(default_factory=dict)
    last_checked_utc: str = field(default_factory=_utc_now)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d


class BaseConnector:
    connector_id: str
    name: str
    kind: Literal["paper", "mt5", "ccxt", "solana"]

    def status(self) -> ConnectorStatus:
        raise NotImplementedError

    def test_connection(self) -> ConnectorStatus:
        return self.status()

    def fetch_quote(self, symbol: str) -> dict[str, Any]:
        raise NotImplementedError(f"{self.name} does not support live quotes")


class PaperConnector(BaseConnector):
    connector_id = "paper"
    name = "Built-in Paper Account"
    kind = "paper"

    def __init__(self, starting_balance: Decimal = Decimal("10000.00"), currency: str = "USD"):
        self.starting_balance = starting_balance
        self.currency = currency

    def status(self) -> ConnectorStatus:
        return ConnectorStatus(
            connector_id=self.connector_id,
            name=self.name,
            kind=self.kind,
            connected=True,
            mode="paper",
            status_text="Ready (Simulated Paper Account)",
            capabilities=ConnectorCapabilities(
                historical_candles=True,
                realtime_quotes=True,
                bid_ask_spread=True,
                paper_execution=True,
                demo_execution=False,
                live_execution=False,
                short_selling=True,
            ),
            account_summary={
                "starting_balance": str(self.starting_balance),
                "currency": self.currency,
                "live_execution": "disabled (fail-closed)",
            },
        )


class MT5Connector(BaseConnector):
    connector_id = "mt5"
    name = "MetaTrader 5 (Forex & XAU/USD)"
    kind = "mt5"

    def __init__(self, login: str = "", server: str = "", password: str = "", path: str = ""):
        self.login = login
        self.server = server
        self.password = password  # Never logged or serialized
        self.path = path

    def status(self) -> ConnectorStatus:
        caps = ConnectorCapabilities(
            historical_candles=True,
            realtime_quotes=True,
            bid_ask_spread=True,
            paper_execution=False,
            demo_execution=False,
            live_execution=False,
            short_selling=True,
        )
        try:
            import MetaTrader5 as mt5  # type: ignore
        except ImportError:
            return ConnectorStatus(
                connector_id=self.connector_id,
                name=self.name,
                kind=self.kind,
                connected=False,
                mode="unavailable",
                status_text="MetaTrader5 Python package not installed",
                capabilities=caps,
                error="Install MetaTrader5 package on Windows with MT5 Terminal running for demo connectivity.",
            )

        if not self.login or not self.server:
            return ConnectorStatus(
                connector_id=self.connector_id,
                name=self.name,
                kind=self.kind,
                connected=False,
                mode="unavailable",
                status_text="MT5 demo credentials not configured",
                capabilities=caps,
                error="Configure MT5 Demo Login and Server in Settings.",
            )

        try:
            init_ok = mt5.initialize(path=self.path) if self.path else mt5.initialize()
            if not init_ok:
                return ConnectorStatus(
                    connector_id=self.connector_id,
                    name=self.name,
                    kind=self.kind,
                    connected=False,
                    mode="unavailable",
                    status_text="MT5 terminal initialization failed",
                    capabilities=caps,
                    error=str(mt5.last_error()),
                )
            if self.password:
                auth_ok = mt5.login(int(self.login), password=self.password, server=self.server)
                if not auth_ok:
                    mt5.shutdown()
                    return ConnectorStatus(
                        connector_id=self.connector_id,
                        name=self.name,
                        kind=self.kind,
                        connected=False,
                        mode="unavailable",
                        status_text="MT5 demo login failed",
                        capabilities=caps,
                        error=str(mt5.last_error()),
                    )
            info = mt5.account_info()
            summary = {}
            is_demo = True
            if info is not None:
                is_demo = getattr(info, "trade_mode", 0) == 0  # ACCOUNT_TRADE_MODE_DEMO == 0
                summary = {
                    "login": getattr(info, "login", self.login),
                    "server": getattr(info, "server", self.server),
                    "balance": str(getattr(info, "balance", "0")),
                    "equity": str(getattr(info, "equity", "0")),
                    "currency": getattr(info, "currency", "USD"),
                    "trade_mode": "DEMO" if is_demo else "LIVE_BLOCKED",
                }
            mt5.shutdown()
            if not is_demo:
                return ConnectorStatus(
                    connector_id=self.connector_id,
                    name=self.name,
                    kind=self.kind,
                    connected=False,
                    mode="unavailable",
                    status_text="Live MT5 account blocked (fail-closed)",
                    capabilities=caps,
                    account_summary=summary,
                    error="Only MT5 Demo accounts are permitted in V6 MVP.",
                )
            return ConnectorStatus(
                connector_id=self.connector_id,
                name=self.name,
                kind=self.kind,
                connected=True,
                mode="demo",
                status_text=f"Connected to MT5 Demo ({self.server})",
                capabilities=caps,
                account_summary=summary,
            )
        except Exception as exc:
            return ConnectorStatus(
                connector_id=self.connector_id,
                name=self.name,
                kind=self.kind,
                connected=False,
                mode="unavailable",
                status_text="MT5 connection error",
                capabilities=caps,
                error=str(exc),
            )


class CCXTConnector(BaseConnector):
    def __init__(
        self,
        exchange_id: str = "binance",
        api_key: str = "",
        api_secret: str = "",
        testnet: bool = True,
    ):
        self.exchange_id = exchange_id.lower().strip()
        self.connector_id = f"ccxt_{self.exchange_id}"
        self.name = f"CCXT {self.exchange_id.capitalize()}"
        self.kind = "ccxt"
        self.api_key = api_key
        self.api_secret = api_secret
        self.testnet = testnet

    def status(self) -> ConnectorStatus:
        caps = ConnectorCapabilities(
            historical_candles=True,
            realtime_quotes=True,
            bid_ask_spread=True,
            paper_execution=False,
            demo_execution=False,
            live_execution=False,
            short_selling=False,
        )
        try:
            import ccxt  # type: ignore
        except ImportError:
            return ConnectorStatus(
                connector_id=self.connector_id,
                name=self.name,
                kind=self.kind,
                connected=False,
                mode="unavailable",
                status_text="ccxt package not installed",
                capabilities=caps,
                error="Install ccxt in the terminal environment to enable crypto exchange connectivity.",
            )

        if not hasattr(ccxt, self.exchange_id):
            return ConnectorStatus(
                connector_id=self.connector_id,
                name=self.name,
                kind=self.kind,
                connected=False,
                mode="unavailable",
                status_text=f"Unsupported exchange: {self.exchange_id}",
                capabilities=caps,
                error=f"Exchange '{self.exchange_id}' not found in ccxt.",
            )

        try:
            cls = getattr(ccxt, self.exchange_id)
            kwargs: dict[str, Any] = {"enableRateLimit": True, "timeout": 5000}
            if self.api_key and self.api_secret:
                kwargs["apiKey"] = self.api_key
                kwargs["secret"] = self.api_secret
            exchange = cls(kwargs)
            if self.testnet and hasattr(exchange, "set_sandbox_mode"):
                exchange.set_sandbox_mode(True)
            mode: Literal["testnet", "read-only"] = "testnet" if (self.testnet and self.api_key) else "read-only"
            return ConnectorStatus(
                connector_id=self.connector_id,
                name=self.name,
                kind=self.kind,
                connected=True,
                mode=mode,
                status_text=f"Ready ({mode})",
                capabilities=caps,
                account_summary={
                    "exchange": self.exchange_id,
                    "testnet": self.testnet,
                    "authenticated": bool(self.api_key),
                },
            )
        except Exception as exc:
            return ConnectorStatus(
                connector_id=self.connector_id,
                name=self.name,
                kind=self.kind,
                connected=False,
                mode="unavailable",
                status_text="CCXT initialization error",
                capabilities=caps,
                error=str(exc),
            )


class SolanaRPCConnector(BaseConnector):
    connector_id = "solana"
    name = "Solana RPC (Public Wallet Monitor)"
    kind = "solana"

    def __init__(self, rpc_url: str = "https://api.mainnet-beta.solana.com", wallet_address: str = ""):
        self.rpc_url = rpc_url.strip()
        self.wallet_address = wallet_address.strip()

    def status(self) -> ConnectorStatus:
        caps = ConnectorCapabilities(
            historical_candles=False,
            realtime_quotes=False,
            bid_ask_spread=False,
            paper_execution=False,
            demo_execution=False,
            live_execution=False,
            short_selling=False,
            wallet_monitoring=True,
        )
        if not self.wallet_address:
            return ConnectorStatus(
                connector_id=self.connector_id,
                name=self.name,
                kind=self.kind,
                connected=False,
                mode="unavailable",
                status_text="No public wallet address configured",
                capabilities=caps,
                error="Provide a public Solana wallet address (no seed phrase or private key).",
            )

        try:
            payload = json.dumps({
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getBalance",
                "params": [self.wallet_address],
            }).encode("utf-8")
            req = urllib.request.Request(
                self.rpc_url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            if "error" in body:
                return ConnectorStatus(
                    connector_id=self.connector_id,
                    name=self.name,
                    kind=self.kind,
                    connected=False,
                    mode="unavailable",
                    status_text="Solana RPC returned error",
                    capabilities=caps,
                    error=str(body["error"]),
                )
            lamports = body.get("result", {}).get("value")
            if type(lamports) is not int or lamports < 0:
                raise ValueError("Invalid Solana balance response")
            sol_balance = Decimal(lamports) / Decimal("1000000000")
            return ConnectorStatus(
                connector_id=self.connector_id,
                name=self.name,
                kind=self.kind,
                connected=True,
                mode="read-only",
                status_text="Connected (Public Wallet Monitor)",
                capabilities=caps,
                account_summary={
                    "wallet": self.wallet_address,
                    "sol_balance": f"{sol_balance:.6f}",
                    "signing": "external-wallet-only (no private keys stored)",
                },
            )
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
            return ConnectorStatus(
                connector_id=self.connector_id,
                name=self.name,
                kind=self.kind,
                connected=False,
                mode="unavailable",
                status_text="Solana RPC unreachable",
                capabilities=caps,
                error=str(exc),
            )


class SyntheticMarketAdapter:
    """Deterministic clearly labeled synthetic market observation adapter."""

    def __init__(self) -> None:
        self._tick = 0

    def fetch_quote(self, symbol: str) -> dict[str, Any]:
        self._tick += 1
        base = Decimal("95000.00") if "BTC" in symbol.upper() else Decimal("2650.00")
        offset = Decimal(str(((self._tick % 7) - 3) * 2.5))
        price = base + offset
        spread = Decimal("0.50") if "BTC" not in symbol.upper() else Decimal("5.00")
        return {
            "symbol": symbol,
            "price": str(price),
            "bid": str(price - spread / Decimal("2")),
            "ask": str(price + spread / Decimal("2")),
            "timestamp_utc": _utc_now(),
            "source": "synthetic-deterministic-fixture",
            "provenance": "offline-synthetic-wave",
            "synthetic": True,
        }


def fetch_ccxt_public_quote(exchange_id: str, symbol: str, *, testnet: bool = True) -> dict[str, Any]:
    """Fetch authorized public ticker from CCXT exchange with explicit provenance."""
    import ccxt  # type: ignore

    cls = getattr(ccxt, exchange_id.lower().strip())
    exchange = cls({
        "enableRateLimit": True, "timeout": 5000,
        "options": {"defaultType": "spot", "fetchMarkets": {"types": ["spot"]}},
    })
    exchange.has["fetchCurrencies"] = False
    if testnet and hasattr(exchange, "set_sandbox_mode"):
        exchange.set_sandbox_mode(True)
    ticker = exchange.fetch_ticker(symbol)
    last = ticker.get("last") or ticker.get("close") or ticker.get("bid")
    if last is None:
        raise ValueError(f"No price returned by {exchange_id} for {symbol}")
    bid = ticker.get("bid") or last
    ask = ticker.get("ask") or last
    return {
        "symbol": symbol,
        "price": str(last),
        "bid": str(bid),
        "ask": str(ask),
        "timestamp_utc": _utc_now(),
        "source": f"ccxt:{exchange_id}:{'testnet' if testnet else 'public-readonly'}",
        "provenance": "ccxt-public-ticker",
        "synthetic": False,
    }


def fetch_mt5_demo_quote(connector: MT5Connector, symbol: str) -> dict[str, Any]:
    """Fetch bid/ask tick from authorized local Windows MT5 demo terminal."""
    import MetaTrader5 as mt5  # type: ignore

    st = connector.status()
    if not st.connected:
        raise RuntimeError(st.error or st.status_text)
    init_ok = mt5.initialize(path=connector.path) if connector.path else mt5.initialize()
    if not init_ok:
        raise RuntimeError(f"MT5 initialize failed: {mt5.last_error()}")
    try:
        info = mt5.account_info()
        if info is None or getattr(info, "trade_mode", 1) != 0:
            raise RuntimeError("MT5 account is not a verified DEMO account")
        mt5_sym = symbol.replace("/", "")
        tick = mt5.symbol_info_tick(mt5_sym)
        if tick is None:
            raise RuntimeError(f"No tick for {mt5_sym}")
        bid = Decimal(str(tick.bid))
        ask = Decimal(str(tick.ask))
        mid = (bid + ask) / Decimal("2")
        return {
            "symbol": symbol,
            "price": str(mid),
            "bid": str(bid),
            "ask": str(ask),
            "timestamp_utc": _utc_now(),
            "source": f"mt5:demo:{connector.server}",
            "provenance": "mt5-demo-tick",
            "synthetic": False,
        }
    finally:
        mt5.shutdown()
