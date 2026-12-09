"""Bounded background autonomous strategy runner for V6 Paper Trading.

Pipeline:
Market observation -> market analysis -> deterministic strategy -> BUY/SELL/HOLD
-> risk validation (PaperTradingEngine) -> simulated execution -> position & SL/TP management.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
import threading
import time
from typing import Any, Callable
from uuid import uuid4

from azworxquant.v6.paper_engine import PaperTradingEngine


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class RunnerConfig:
    symbol: str = "XAU/USD"
    strategy: str = "S2"
    qty: Decimal = Decimal("0.5")
    interval_seconds: float = 2.0
    max_ticks: int = 1000
    stop_loss_pct: Decimal = Decimal("0.015")
    take_profit_pct: Decimal = Decimal("0.03")


class AutonomousStrategyRunner:
    """Thread-safe, bounded autonomous strategy runner with start/pause/resume/stop."""

    def __init__(
        self,
        engine: PaperTradingEngine,
        price_provider: Callable[[str], dict[str, Any]],
        *,
        config: RunnerConfig | None = None,
    ) -> None:
        self.engine = engine
        self.price_provider = price_provider
        self.config = config or RunnerConfig()
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._state: str = "stopped"  # stopped | running | paused
        self._ticks_processed: int = 0
        self._last_error: str = ""
        self._last_decision: dict[str, Any] | None = None
        self._price_window: deque[Decimal] = deque(maxlen=20)
        self._history: deque[dict[str, Any]] = deque(maxlen=100)

    def status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "state": self._state,
                "symbol": self.config.symbol,
                "strategy": self.config.strategy,
                "qty": str(self.config.qty),
                "interval_seconds": self.config.interval_seconds,
                "ticks_processed": self._ticks_processed,
                "last_error": self._last_error,
                "last_decision": self._last_decision,
                "history": list(self._history),
            }

    def start(self, *, symbol: str | None = None, strategy: str | None = None, qty: Decimal | None = None) -> dict[str, Any]:
        with self._lock:
            if self._state == "running" and self._thread and self._thread.is_alive():
                return self.status()
            if symbol:
                self.config.symbol = symbol
            if strategy:
                self.config.strategy = strategy
            if qty is not None and qty > 0:
                self.config.qty = qty
            self._stop_event.clear()
            self._pause_event.clear()
            self._state = "running"
            self._last_error = ""
            self.engine.set_operating_mode("autonomous")
            self._thread = threading.Thread(target=self._run_loop, name="aq-autonomous-runner", daemon=True)
            self._thread.start()
        return self.status()

    def pause(self) -> dict[str, Any]:
        with self._lock:
            if self._state == "running":
                self._pause_event.set()
                self._state = "paused"
        return self.status()

    def resume(self) -> dict[str, Any]:
        with self._lock:
            if self._state == "paused":
                self._pause_event.clear()
                self._state = "running"
        return self.status()

    def stop(self) -> dict[str, Any]:
        with self._lock:
            self._stop_event.set()
            self._pause_event.clear()
            self._state = "stopped"
            t = self._thread
        if t and t.is_alive() and threading.current_thread() is not t:
            t.join(timeout=3.0)
        return self.status()

    def step_once(self) -> dict[str, Any]:
        """Execute a single deterministic observation -> analysis -> decision -> risk -> execution cycle."""
        obs = self.price_provider(self.config.symbol)
        price = Decimal(str(obs["price"]))
        source = str(obs.get("source", "unknown"))
        ts = str(obs.get("timestamp_utc", _utc_now()))

        self._price_window.append(price)
        self.engine.mark_to_market(self.config.symbol, price)
        exits = self.engine.check_protective_exits(self.config.symbol, price)

        decision = "HOLD"
        reason = "Insufficient observations for signal"
        if len(self._price_window) >= 3:
            avg = sum(self._price_window) / Decimal(len(self._price_window))
            prev = self._price_window[-2]
            if price > avg and price > prev:
                decision = "BUY"
                reason = f"Momentum/trend above {len(self._price_window)}-tick mean ({avg:.2f})"
            elif price < avg and price < prev:
                decision = "SELL"
                reason = f"Mean-reversion/breakdown below {len(self._price_window)}-tick mean ({avg:.2f})"
            else:
                decision = "HOLD"
                reason = f"Price {price:.2f} consolidating near mean {avg:.2f}"

        sl = price * (Decimal("1") - self.config.stop_loss_pct) if decision == "BUY" else price * (Decimal("1") + self.config.stop_loss_pct)
        tp = price * (Decimal("1") + self.config.take_profit_pct) if decision == "BUY" else price * (Decimal("1") - self.config.take_profit_pct)

        exec_result: dict[str, Any] = {"status": "hold"}
        if decision in ("BUY", "SELL"):
            exec_result = self.engine.submit_signal(
                symbol=self.config.symbol,
                decision=decision,
                price=price,
                qty=self.config.qty,
                strategy=self.config.strategy,
                reason=f"[{source}] {reason}",
                stop_loss=sl,
                take_profit=tp,
                client_order_id=f"auto-{uuid4().hex[:12]}",
            )

        record = {
            "utc": ts,
            "symbol": self.config.symbol,
            "price": str(price),
            "source": source,
            "decision": decision,
            "reason": reason,
            "execution": exec_result,
            "protective_exits": exits,
        }
        with self._lock:
            self._ticks_processed += 1
            self._last_decision = record
            self._history.appendleft(record)
        return record

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            if self._ticks_processed >= self.config.max_ticks:
                with self._lock:
                    self._state = "stopped"
                break
            if self._pause_event.is_set():
                time.sleep(0.2)
                continue
            try:
                self.step_once()
            except Exception as exc:
                with self._lock:
                    self._last_error = str(exc)
            time.sleep(max(0.5, self.config.interval_seconds))
