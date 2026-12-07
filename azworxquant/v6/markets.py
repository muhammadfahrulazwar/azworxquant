"""Multi-market instrument and read-only market-data contracts for V6.1 Mission 10.

Covers Forex/Metals (XAU/USD, EUR/USD, GBP/USD), Crypto (CCXT-shaped read-only
metadata mapped from pinned upstream cd8f0d53209ccdce049e9025d6bab1c83db395b4),
and Solana memecoins (PumpPortal/Helius/DEX Screener architectural interfaces).
No private accounts, wallets, paid endpoints, or order submission.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
import hashlib


@dataclass(frozen=True)
class MarketInstrument:
    symbol: str
    market_class: str  # "forex_metals" | "crypto" | "solana_memecoin"
    instrument_id: str
    price_precision: int
    price_tick: Decimal
    quantity_step: Decimal
    session: str
    typical_spread: Decimal
    fee_bps: Decimal
    rollover_bps: Decimal
    slippage_bps: Decimal
    data_admission: str = "synthetic-only"


FOREX_METALS_SPECS: dict[str, MarketInstrument] = {
    "XAU/USD": MarketInstrument(
        symbol="XAU/USD",
        market_class="forex_metals",
        instrument_id="XAU/USD.V6SIM",
        price_precision=2,
        price_tick=Decimal("0.01"),
        quantity_step=Decimal("1"),
        session="24/5 EST (UTC-05:00)",
        typical_spread=Decimal("0.20"),
        fee_bps=Decimal("2.5"),
        rollover_bps=Decimal("0.5"),
        slippage_bps=Decimal("1.0"),
    ),
    "EUR/USD": MarketInstrument(
        symbol="EUR/USD",
        market_class="forex_metals",
        instrument_id="EUR/USD.V6SIM",
        price_precision=5,
        price_tick=Decimal("0.00001"),
        quantity_step=Decimal("1000"),
        session="24/5 UTC",
        typical_spread=Decimal("0.00010"),
        fee_bps=Decimal("1.0"),
        rollover_bps=Decimal("0.3"),
        slippage_bps=Decimal("0.5"),
    ),
    "GBP/USD": MarketInstrument(
        symbol="GBP/USD",
        market_class="forex_metals",
        instrument_id="GBP/USD.V6SIM",
        price_precision=5,
        price_tick=Decimal("0.00001"),
        quantity_step=Decimal("1000"),
        session="24/5 UTC",
        typical_spread=Decimal("0.00015"),
        fee_bps=Decimal("1.2"),
        rollover_bps=Decimal("0.4"),
        slippage_bps=Decimal("0.8"),
    ),
}


@dataclass(frozen=True)
class NormalizedMarketQuote:
    event_utc: datetime
    instrument_id: str
    symbol: str
    bid: Decimal
    ask: Decimal
    source: str
    source_sha256: str

    def __post_init__(self) -> None:
        if self.event_utc.tzinfo is None or self.event_utc.utcoffset() != timezone.utc.utcoffset(None):
            raise ValueError("event_utc must be UTC")
        if self.bid <= 0 or self.ask < self.bid:
            raise ValueError("invalid bid/ask quote")


class CCXTReadOnlyAdapter:
    """Read-only market-data & instrument mapper aligned with CCXT (MIT, cd8f0d53)."""

    upstream_revision = "cd8f0d53209ccdce049e9025d6bab1c83db395b4"
    upstream_license = "MIT"
    can_submit_orders = False

    def map_market_metadata(self, ccxt_market: dict) -> MarketInstrument:
        symbol = str(ccxt_market["symbol"])
        precision = ccxt_market.get("precision", {})
        price_prec = int(precision.get("price", 2))
        tick = Decimal(10) ** (-price_prec)
        return MarketInstrument(
            symbol=symbol,
            market_class="crypto",
            instrument_id=f"{symbol}.{str(ccxt_market.get('exchange', 'CCXT_RO')).upper()}",
            price_precision=price_prec,
            price_tick=tick,
            quantity_step=Decimal(str(ccxt_market.get("min_qty", "0.0001"))),
            session="24/7 UTC",
            typical_spread=Decimal(str(ccxt_market.get("typical_spread", "0.10"))),
            fee_bps=Decimal(str(ccxt_market.get("taker_bps", "10.0"))),
            rollover_bps=Decimal("0"),
            slippage_bps=Decimal("2.0"),
            data_admission=str(ccxt_market.get("data_admission", "synthetic-only")),
        )

    def normalize_ticker(self, ticker: dict, instrument: MarketInstrument, raw_sha256: str) -> NormalizedMarketQuote:
        ts_ms = int(ticker["timestamp"])
        dt = datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc)
        return NormalizedMarketQuote(
            event_utc=dt,
            instrument_id=instrument.instrument_id,
            symbol=instrument.symbol,
            bid=Decimal(str(ticker["bid"])),
            ask=Decimal(str(ticker["ask"])),
            source="ccxt-readonly-fixture",
            source_sha256=raw_sha256,
        )


@dataclass(frozen=True)
class TokenRiskMetadata:
    mint_authority_revoked: bool
    freeze_authority_revoked: bool
    top10_holder_pct: Decimal
    liquidity_usd: Decimal

    @property
    def passes_basic_checks(self) -> bool:
        return (
            self.mint_authority_revoked
            and self.freeze_authority_revoked
            and self.top10_holder_pct <= Decimal("35.0")
            and self.liquidity_usd >= Decimal("10000")
        )


@dataclass(frozen=True)
class SolanaTokenRecord:
    mint: str
    symbol: str
    decimals: int
    pool_address: str
    provider_provenance: str
    price_usd: Decimal
    fee_bps: Decimal
    slippage_bps: Decimal
    risk: TokenRiskMetadata


class SolanaMarketAdapter:
    """Read-only synthetic adapter for PumpPortal/Helius/DEX Screener shaped records."""

    can_create_wallet = False
    can_submit_transactions = False

    def normalize_token(self, payload: dict) -> tuple[MarketInstrument, SolanaTokenRecord]:
        mint = str(payload["mint"])
        if len(mint) < 32:
            raise ValueError("invalid Solana mint address")
        risk = TokenRiskMetadata(
            mint_authority_revoked=bool(payload["mint_authority_revoked"]),
            freeze_authority_revoked=bool(payload["freeze_authority_revoked"]),
            top10_holder_pct=Decimal(str(payload["top10_holder_pct"])),
            liquidity_usd=Decimal(str(payload["liquidity_usd"])),
        )
        record = SolanaTokenRecord(
            mint=mint,
            symbol=str(payload["symbol"]),
            decimals=int(payload["decimals"]),
            pool_address=str(payload["pool_address"]),
            provider_provenance=str(payload["provider_provenance"]),
            price_usd=Decimal(str(payload["price_usd"])),
            fee_bps=Decimal(str(payload.get("fee_bps", "100"))),
            slippage_bps=Decimal(str(payload.get("slippage_bps", "150"))),
            risk=risk,
        )
        instrument = MarketInstrument(
            symbol=f"{record.symbol}/USD",
            market_class="solana_memecoin",
            instrument_id=f"{record.mint[:12]}.SOL_RO",
            price_precision=9,
            price_tick=Decimal("0.000000001"),
            quantity_step=Decimal("1"),
            session="24/7 UTC",
            typical_spread=Decimal("0.0001"),
            fee_bps=record.fee_bps,
            rollover_bps=Decimal("0"),
            slippage_bps=record.slippage_bps,
            data_admission="synthetic-only",
        )
        return instrument, record


def list_supported_markets() -> list[dict]:
    """Return sanitized market catalog for the operator dashboard."""
    return [
        {
            "symbol": spec.symbol,
            "market_class": spec.market_class,
            "instrument_id": spec.instrument_id,
            "price_precision": spec.price_precision,
            "session": spec.session,
            "data_admission": spec.data_admission,
        }
        for spec in FOREX_METALS_SPECS.values()
    ]


def digest_payload(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
