"""Deterministic, SQLite-persisted Paper Trading & Execution Engine.

Supports:
- Manual, Semi-Automatic (order intents), and Autonomous modes
- Long and Short positions, Stop Loss, Take Profit, Position Sizing
- Trading fees, slippage, duplicate-order prevention, and Emergency Stop
- Realized/Unrealized PnL, Equity Curve, Drawdown, Win Rate, Profit Factor
- Restart recovery from SQLite
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import sqlite3
from typing import Any, Literal
from uuid import uuid4

OperatingMode = Literal["manual", "semi-auto", "autonomous"]
Side = Literal["BUY", "SELL"]
OrderType = Literal["MARKET", "LIMIT"]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _q(val: Decimal, places: str = "0.01") -> Decimal:
    return val.quantize(Decimal(places), rounding=ROUND_HALF_UP)


def _position_pnl(position, price: Decimal) -> Decimal:
    change = price - Decimal(position["entry_price"])
    quantity = Decimal(position["qty"])
    return change * quantity if position["side"] == "BUY" else -change * quantity


@dataclass
class EngineConfig:
    starting_balance: Decimal = Decimal("10000.00")
    fee_bps: Decimal = Decimal("5")  # 0.05%
    slippage_bps: Decimal = Decimal("2")  # 0.02%
    max_drawdown_pct: Decimal = Decimal("15.0")
    max_position_pct: Decimal = Decimal("25.0")
    max_aggregate_exposure_pct: Decimal = Decimal("100.0")
    operating_mode: OperatingMode = "manual"
    allow_short: bool = True


class PaperTradingEngine:
    def __init__(self, db_path: Path, config: EngineConfig | None = None):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.config = config or EngineConfig()
        self._init_db()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS account_state (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    starting_balance TEXT NOT NULL,
                    cash_balance TEXT NOT NULL,
                    peak_equity TEXT NOT NULL,
                    operating_mode TEXT NOT NULL,
                    emergency_stopped INTEGER NOT NULL DEFAULT 0,
                    updated_utc TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS positions (
                    position_id TEXT PRIMARY KEY,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    qty TEXT NOT NULL,
                    entry_price TEXT NOT NULL,
                    current_price TEXT NOT NULL,
                    stop_loss TEXT,
                    take_profit TEXT,
                    strategy TEXT NOT NULL,
                    status TEXT NOT NULL,
                    realized_pnl TEXT NOT NULL DEFAULT '0',
                    opened_utc TEXT NOT NULL,
                    closed_utc TEXT
                );
                CREATE TABLE IF NOT EXISTS orders (
                    order_id TEXT PRIMARY KEY,
                    client_order_id TEXT UNIQUE NOT NULL,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    order_type TEXT NOT NULL,
                    qty TEXT NOT NULL,
                    price TEXT NOT NULL,
                    fee TEXT NOT NULL,
                    strategy TEXT NOT NULL,
                    status TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    created_utc TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS equity_curve (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    utc TEXT NOT NULL,
                    equity TEXT NOT NULL,
                    cash TEXT NOT NULL,
                    unrealized_pnl TEXT NOT NULL,
                    drawdown_pct TEXT NOT NULL
                );
                """
            )
            conn.execute("BEGIN IMMEDIATE")
            columns = {row["name"] for row in conn.execute("PRAGMA table_info(orders)")}
            if "filled_utc" not in columns:
                conn.execute("ALTER TABLE orders ADD COLUMN filled_utc TEXT")
            row = conn.execute("SELECT id FROM account_state WHERE id = 1").fetchone()
            if row is None:
                bal = str(_q(self.config.starting_balance))
                now = _utc_now()
                conn.execute(
                    "INSERT INTO account_state (id, starting_balance, cash_balance, peak_equity, operating_mode, emergency_stopped, updated_utc) VALUES (1, ?, ?, ?, ?, 0, ?)",
                    (bal, bal, bal, self.config.operating_mode, now),
                )
                conn.execute(
                    "INSERT INTO equity_curve (utc, equity, cash, unrealized_pnl, drawdown_pct) VALUES (?, ?, ?, '0.00', '0.00')",
                    (now, bal, bal),
                )

    def reset_account(self, starting_balance: Decimal | None = None) -> dict[str, Any]:
        requested = starting_balance if starting_balance is not None else self.config.starting_balance
        if not requested.is_finite() or requested <= 0:
            raise ValueError("invalid_starting_balance")
        bal = _q(requested)
        now = _utc_now()
        with self._connect() as conn:
            conn.execute("DELETE FROM positions")
            conn.execute("DELETE FROM orders")
            conn.execute("DELETE FROM equity_curve")
            conn.execute(
                "UPDATE account_state SET starting_balance=?, cash_balance=?, peak_equity=?, operating_mode='manual', updated_utc=? WHERE id=1",
                (str(bal), str(bal), str(bal), now),
            )
            conn.execute(
                "INSERT INTO equity_curve (utc, equity, cash, unrealized_pnl, drawdown_pct) VALUES (?, ?, ?, '0.00', '0.00')",
                (now, str(bal), str(bal)),
            )
        return self.get_summary()

    def set_operating_mode(self, mode: OperatingMode) -> dict[str, Any]:
        if mode not in ("manual", "semi-auto", "autonomous"):
            raise ValueError(f"Invalid operating mode: {mode}")
        self.config.operating_mode = mode
        with self._connect() as conn:
            conn.execute(
                "UPDATE account_state SET operating_mode=?, updated_utc=? WHERE id=1",
                (mode, _utc_now()),
            )
        return self.get_summary()

    def _apply_slippage(self, price: Decimal, side: Side) -> Decimal:
        slip = price * (self.config.slippage_bps / Decimal("10000"))
        return price + slip if side == "BUY" else price - slip

    def _calc_fee(self, notional: Decimal) -> Decimal:
        return _q(notional * (self.config.fee_bps / Decimal("10000")), "0.0001")

    def submit_signal(
        self,
        *,
        symbol: str,
        decision: Literal["BUY", "SELL", "HOLD"],
        price: Decimal,
        qty: Decimal,
        strategy: str = "S2",
        reason: str = "",
        stop_loss: Decimal | None = None,
        take_profit: Decimal | None = None,
        client_order_id: str | None = None,
    ) -> dict[str, Any]:
        if decision == "HOLD":
            return {"status": "hold", "decision": "HOLD", "reason": reason}

        cid = client_order_id or f"{symbol}-{decision}-{uuid4().hex[:12]}"
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            acct = conn.execute("SELECT * FROM account_state WHERE id=1").fetchone()
            if acct["emergency_stopped"]:
                return {"status": "blocked", "reason": "Emergency stop is active"}

            existing = conn.execute("SELECT order_id, status FROM orders WHERE client_order_id=?", (cid,)).fetchone()
            if existing is not None:
                return {"status": "duplicate_ignored", "order_id": existing["order_id"]}

            mode = acct["operating_mode"]
            if mode == "manual":
                return {
                    "status": "signal_only",
                    "decision": decision,
                    "symbol": symbol,
                    "price": str(price),
                    "qty": str(qty),
                    "reason": reason,
                }

            if mode == "semi-auto":
                order_id = uuid4().hex[:16]
                conn.execute(
                    "INSERT INTO orders (order_id, client_order_id, symbol, side, order_type, qty, price, fee, strategy, status, reason, created_utc) VALUES (?, ?, ?, ?, 'MARKET', ?, ?, '0', ?, 'PENDING_APPROVAL', ?, ?)",
                    (order_id, cid, symbol, decision, str(qty), str(price), strategy, reason, _utc_now()),
                )
                return {"status": "pending_approval", "order_id": order_id, "decision": decision}

        # Autonomous mode -> execute immediately
        return self._execute_order(
            symbol=symbol,
            side=decision,
            price=price,
            qty=qty,
            strategy=strategy,
            reason=reason,
            stop_loss=stop_loss,
            take_profit=take_profit,
            client_order_id=cid,
        )

    def approve_order(self, order_id: str, current_price: Decimal | None = None) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM orders WHERE order_id=? AND status='PENDING_APPROVAL'", (order_id,)).fetchone()
            if row is None:
                return {"status": "not_found", "order_id": order_id}
            price = current_price if current_price is not None else Decimal(row["price"])
        return self._execute_order(
            symbol=row["symbol"],
            side=row["side"],
            price=price,
            qty=Decimal(row["qty"]),
            strategy=row["strategy"],
            reason=row["reason"],
            client_order_id=row["client_order_id"],
            approval_id=order_id,
        )

    def close_position(self, position_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            position = conn.execute(
                "SELECT * FROM positions WHERE position_id=? AND status='OPEN'", (position_id,),
            ).fetchone()
        if position is None:
            return {"status": "not_found"}
        return self._execute_order(
            symbol=position["symbol"], side="SELL" if position["side"] == "BUY" else "BUY",
            price=Decimal(position["current_price"]), qty=Decimal(position["qty"]),
            strategy=position["strategy"], reason="Operator close position",
            client_order_id=f"close-{position_id}", position_id=position_id,
        )

    def _execute_order(
        self,
        *,
        symbol: str,
        side: Side,
        price: Decimal,
        qty: Decimal,
        strategy: str,
        reason: str,
        stop_loss: Decimal | None = None,
        take_profit: Decimal | None = None,
        client_order_id: str,
        approval_id: str | None = None,
        position_id: str | None = None,
    ) -> dict[str, Any]:
        if not price.is_finite() or price <= 0:
            return {"status": "rejected", "reason": "Price must be a finite positive number"}
        if not qty.is_finite() or qty <= 0:
            return {"status": "rejected", "reason": "Quantity must be a finite positive number"}
        fill_price = _q(self._apply_slippage(price, side), "0.0001")
        notional = fill_price * qty
        fee = self._calc_fee(notional)
        now = _utc_now()
        order_id = approval_id or uuid4().hex[:16]

        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            acct = conn.execute("SELECT * FROM account_state WHERE id=1").fetchone()
            if acct["emergency_stopped"]:
                return {"status": "blocked", "reason": "Emergency stop active"}
            existing = conn.execute(
                "SELECT order_id, status FROM orders WHERE client_order_id=?", (client_order_id,),
            ).fetchone()
            if approval_id:
                if existing is None or existing["order_id"] != approval_id or existing["status"] != "PENDING_APPROVAL":
                    return {"status": "not_found", "order_id": approval_id}
            elif existing is not None:
                return {"status": "duplicate_ignored", "order_id": existing["order_id"]}
            elif position_id is None and acct["operating_mode"] != "autonomous":
                return {"status": "blocked", "reason": "Operating mode changed"}
            cash = Decimal(acct["cash_balance"])

            open_pos = conn.execute(
                "SELECT * FROM positions WHERE symbol=? AND status='OPEN' AND side<>? "
                "AND (? IS NULL OR position_id=?) ORDER BY opened_utc, position_id LIMIT 1",
                (symbol, side, position_id, position_id),
            ).fetchone()
            if position_id is not None and open_pos is None:
                return {"status": "not_found"}
            if open_pos is not None:
                pos_qty = Decimal(open_pos["qty"])
                entry = Decimal(open_pos["entry_price"])
                close_qty = min(pos_qty, qty)
                fee = self._calc_fee(fill_price * close_qty)
                qty = close_qty
                if open_pos["side"] == "BUY":
                    pnl = (fill_price - entry) * close_qty - fee
                else:
                    pnl = (entry - fill_price) * close_qty - fee
                cash = cash + _q(pnl)
                if close_qty < pos_qty:
                    rem_qty = pos_qty - close_qty
                    prev_realized = Decimal(open_pos["realized_pnl"] or "0")
                    conn.execute(
                        "UPDATE positions SET qty=?, current_price=?, realized_pnl=? WHERE position_id=?",
                        (str(rem_qty), str(fill_price), str(_q(prev_realized + pnl)), open_pos["position_id"]),
                    )
                else:
                    prev_realized = Decimal(open_pos["realized_pnl"] or "0")
                    conn.execute(
                        "UPDATE positions SET status='CLOSED', current_price=?, realized_pnl=?, closed_utc=? WHERE position_id=?",
                        (str(fill_price), str(_q(prev_realized + pnl)), now, open_pos["position_id"]),
                    )
            else:
                if side == "SELL" and not self.config.allow_short:
                    return {"status": "rejected", "reason": "Short selling disabled"}
                if notional + fee > cash:
                    return {"status": "rejected", "reason": "Insufficient available balance"}
                if notional > cash * (self.config.max_position_pct / Decimal("100")):
                    return {"status": "rejected", "reason": "Position size exceeds max_position_pct risk limit"}
                open_rows = conn.execute("SELECT qty, current_price, entry_price FROM positions WHERE status='OPEN'").fetchall()
                existing_exposure = sum(
                    Decimal(r["qty"]) * Decimal(r["current_price"] or r["entry_price"]) for r in open_rows
                )
                if existing_exposure + notional > cash * (self.config.max_aggregate_exposure_pct / Decimal("100")):
                    return {"status": "rejected", "reason": "Aggregate exposure exceeds max_aggregate_exposure_pct limit"}
                latest_curve = conn.execute("SELECT drawdown_pct FROM equity_curve ORDER BY rowid DESC LIMIT 1").fetchone()
                if latest_curve is not None and Decimal(latest_curve["drawdown_pct"]) >= self.config.max_drawdown_pct:
                    return {"status": "rejected", "reason": "Maximum drawdown limit reached"}
                cash = cash - fee
                pos_id = uuid4().hex[:16]
                conn.execute(
                    "INSERT INTO positions (position_id, symbol, side, qty, entry_price, current_price, stop_loss, take_profit, strategy, status, realized_pnl, opened_utc) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'OPEN', '0', ?)",
                    (
                        pos_id,
                        symbol,
                        side,
                        str(qty),
                        str(fill_price),
                        str(fill_price),
                        str(stop_loss) if stop_loss is not None else None,
                        str(take_profit) if take_profit is not None else None,
                        strategy,
                        now,
                    ),
                )

            if approval_id:
                conn.execute(
                    "UPDATE orders SET qty=?, price=?, fee=?, status='FILLED', filled_utc=? WHERE order_id=?",
                    (str(qty), str(fill_price), str(fee), now, order_id),
                )
            else:
                conn.execute(
                    "INSERT INTO orders (order_id, client_order_id, symbol, side, order_type, qty, price, fee, strategy, status, reason, created_utc, filled_utc) VALUES (?, ?, ?, ?, 'MARKET', ?, ?, ?, ?, 'FILLED', ?, ?, ?)",
                    (order_id, client_order_id, symbol, side, str(qty), str(fill_price), str(fee), strategy, reason, now, now),
                )
            conn.execute(
                "UPDATE account_state SET cash_balance=?, updated_utc=? WHERE id=1",
                (str(_q(cash)), now),
            )
            self._mark_to_market(conn, symbol, price, now)
        return {"status": "filled", "order_id": order_id, "fill_price": str(fill_price), "fee": str(fee)}

    def mark_to_market(self, symbol: str, current_price: Decimal) -> None:
        if not current_price.is_finite() or current_price <= 0:
            raise ValueError("invalid_market_price")
        with self._connect() as conn:
            self._mark_to_market(conn, symbol, current_price, _utc_now())

    @staticmethod
    def _mark_to_market(conn, symbol: str, current_price: Decimal, now: str) -> None:
        conn.execute(
            "UPDATE positions SET current_price=? WHERE symbol=? AND status='OPEN'",
            (str(current_price), symbol),
        )
        acct = conn.execute("SELECT * FROM account_state WHERE id=1").fetchone()
        cash = Decimal(acct["cash_balance"])
        peak = Decimal(acct["peak_equity"])
        open_rows = conn.execute("SELECT * FROM positions WHERE status='OPEN'").fetchall()
        unrealized = sum(
            (_position_pnl(p, Decimal(p["current_price"])) for p in open_rows), Decimal("0")
        )
        equity = _q(cash + unrealized)
        if equity > peak:
            peak = equity
            conn.execute("UPDATE account_state SET peak_equity=? WHERE id=1", (str(peak),))
        dd_pct = _q(((peak - equity) / peak) * Decimal("100")) if peak > 0 else Decimal("0.00")
        conn.execute(
            "INSERT INTO equity_curve (utc, equity, cash, unrealized_pnl, drawdown_pct) VALUES (?, ?, ?, ?, ?)",
            (now, str(equity), str(_q(cash)), str(_q(unrealized)), str(dd_pct)),
        )

    def emergency_stop(self, market_prices: dict[str, Decimal] | None = None) -> dict[str, Any]:
        now = _utc_now()
        prices = market_prices or {}
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            open_rows = conn.execute("SELECT * FROM positions WHERE status='OPEN'").fetchall()
            for p in open_rows:
                close_price = prices.get(p["symbol"], Decimal(p["current_price"]))
                pnl = _position_pnl(p, close_price)
                acct = conn.execute("SELECT cash_balance FROM account_state WHERE id=1").fetchone()
                new_cash = _q(Decimal(acct["cash_balance"]) + pnl)
                conn.execute("UPDATE account_state SET cash_balance=? WHERE id=1", (str(new_cash),))
                conn.execute(
                    "UPDATE positions SET status='CLOSED', current_price=?, realized_pnl=?, closed_utc=? WHERE position_id=?",
                    (str(close_price), str(_q(Decimal(p["realized_pnl"]) + pnl)), now, p["position_id"]),
                )
            conn.execute("UPDATE orders SET status='CANCELLED' WHERE status='PENDING_APPROVAL'")
            conn.execute("UPDATE account_state SET emergency_stopped=1, operating_mode='manual', updated_utc=? WHERE id=1", (now,))
            acct = conn.execute("SELECT cash_balance, peak_equity FROM account_state WHERE id=1").fetchone()
            cash = Decimal(acct["cash_balance"])
            peak = max(cash, Decimal(acct["peak_equity"]))
            drawdown = _q((peak - cash) / peak * 100) if peak > 0 else Decimal("0.00")
            conn.execute("UPDATE account_state SET peak_equity=? WHERE id=1", (str(peak),))
            conn.execute(
                "INSERT INTO equity_curve (utc, equity, cash, unrealized_pnl, drawdown_pct) VALUES (?, ?, ?, '0.00', ?)",
                (now, str(cash), str(cash), str(drawdown)),
            )
        return self.get_summary()

    def clear_emergency_stop(self) -> dict[str, Any]:
        now = _utc_now()
        with self._connect() as conn:
            conn.execute("UPDATE account_state SET emergency_stopped=0, updated_utc=? WHERE id=1", (now,))
        return self.get_summary()

    def check_protective_exits(self, symbol: str, current_price: Decimal) -> list[dict[str, Any]]:
        """Check open positions for stop_loss or take_profit triggers and execute protective exits."""
        triggered: list[dict[str, Any]] = []
        with self._connect() as conn:
            open_rows = conn.execute(
                "SELECT * FROM positions WHERE symbol=? AND status='OPEN'",
                (symbol,),
            ).fetchall()
        for p in open_rows:
            sl = Decimal(p["stop_loss"]) if p["stop_loss"] else None
            tp = Decimal(p["take_profit"]) if p["take_profit"] else None
            exit_reason = None
            if p["side"] == "BUY":
                if sl is not None and current_price <= sl:
                    exit_reason = f"Stop loss triggered at {current_price} <= {sl}"
                elif tp is not None and current_price >= tp:
                    exit_reason = f"Take profit triggered at {current_price} >= {tp}"
            else:
                if sl is not None and current_price >= sl:
                    exit_reason = f"Stop loss triggered at {current_price} >= {sl}"
                elif tp is not None and current_price <= tp:
                    exit_reason = f"Take profit triggered at {current_price} <= {tp}"
            if exit_reason:
                close_side: Side = "SELL" if p["side"] == "BUY" else "BUY"
                res = self._execute_order(
                    symbol=symbol,
                    side=close_side,
                    price=current_price,
                    qty=Decimal(p["qty"]),
                    strategy=p["strategy"],
                    reason=exit_reason,
                    client_order_id=f"sltp-{p['position_id']}",
                    position_id=p["position_id"],
                )
                triggered.append({"position_id": p["position_id"], "reason": exit_reason, "result": res})
        return triggered

    def record_ai_step(self, step_id: str, record: dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS ai_steps (step_id TEXT PRIMARY KEY, record TEXT NOT NULL)")
            conn.execute("INSERT INTO ai_steps VALUES (?, ?)", (step_id, json.dumps(record)))

    def latest_ai_step(self) -> dict[str, Any] | None:
        with self._connect() as conn:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='ai_steps'").fetchone():
                return None
            row = conn.execute("SELECT record FROM ai_steps ORDER BY rowid DESC LIMIT 1").fetchone()
            return json.loads(row[0]) if row else None

    def get_summary(self) -> dict[str, Any]:
        with self._connect() as conn:
            acct = dict(conn.execute("SELECT * FROM account_state WHERE id=1").fetchone())
            open_pos = [dict(r) for r in conn.execute("SELECT * FROM positions WHERE status='OPEN' ORDER BY opened_utc DESC").fetchall()]
            for position in open_pos:
                position["unrealized_pnl"] = str(_q(_position_pnl(position, Decimal(position["current_price"]))))
            # Count and display rows share one SQLite statement/snapshot.
            closed_pos = [dict(r) for r in conn.execute(
                "SELECT *, COUNT(*) OVER () AS reporting_population FROM positions "
                "WHERE status='CLOSED' ORDER BY closed_utc DESC LIMIT 50").fetchall()]
            closed_population = closed_pos[0]["reporting_population"] if closed_pos else 0
            for position in closed_pos:
                position.pop("reporting_population")
            orders = [dict(r) for r in conn.execute("SELECT * FROM orders ORDER BY created_utc DESC LIMIT 50").fetchall()]
            curve = [dict(r) for r in conn.execute("SELECT * FROM equity_curve ORDER BY seq DESC LIMIT 100").fetchall()]
            curve.reverse()

            wins = [Decimal(p["realized_pnl"]) for p in closed_pos if Decimal(p["realized_pnl"]) > 0]
            losses = [abs(Decimal(p["realized_pnl"])) for p in closed_pos if Decimal(p["realized_pnl"]) < 0]
            total_closed = len(closed_pos)
            win_rate = float(len(wins) / total_closed * 100) if total_closed > 0 else 0.0
            gross_win = sum(wins, Decimal("0"))
            gross_loss = sum(losses, Decimal("0"))
            profit_factor = float(gross_win / gross_loss) if gross_loss > 0 else (99.9 if gross_win > 0 else 0.0)
            realized_pnl = sum(
                (Decimal(value) for (value,) in conn.execute("SELECT realized_pnl FROM positions")),
                Decimal("0"),
            )
            latest_eq = curve[-1]["equity"] if curve else acct["cash_balance"]
            latest_dd = curve[-1]["drawdown_pct"] if curve else "0.00"

            return {
                "operating_mode": acct["operating_mode"],
                "emergency_stopped": bool(acct["emergency_stopped"]),
                "starting_balance": acct["starting_balance"],
                "cash_balance": acct["cash_balance"],
                "equity": latest_eq,
                "realized_pnl": str(_q(realized_pnl)),
                "drawdown_pct": latest_dd,
                "win_rate_pct": round(win_rate, 2),
                "profit_factor": round(profit_factor, 2),
                # Preserve the legacy numeric API; this metadata explains its bounded population.
                "reporting_scope": {
                    "closed_positions_total": closed_population,
                    "closed_positions_returned": total_closed,
                    "closed_positions_truncated": closed_population > total_closed,
                    "legacy_rate_and_factor_scope": "returned_closed_positions",
                    "realized_pnl_scope": "all_positions",
                    "win_rate_defined": total_closed > 0,
                    "profit_factor_defined": gross_loss > 0,
                },
                "open_positions": open_pos,
                "closed_positions": closed_pos,
                "orders": orders,
                "equity_curve": curve,
            }
