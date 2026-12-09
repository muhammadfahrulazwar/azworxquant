"""Bounded, capability-aware AI strategy & trading decision advisor.

All inference is routed exclusively through the authorized TerminalBroker,
preserving provider-bound credentials, automatic routing, token limits, and
cost accounting. Direct unverified HTTP calls are never made.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class AIDecisionProposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["BUY", "SELL", "HOLD"]
    confidence: float = Field(ge=0.0, le=1.0)
    strategy: str = Field(min_length=1, max_length=64)
    reason: str = Field(min_length=1, max_length=512)
    stop_loss_pct: float | None = Field(default=None, ge=0.001, le=0.5)
    take_profit_pct: float | None = Field(default=None, ge=0.001, le=1.0)


def _extract_json_block(text: str) -> dict[str, Any] | None:
    """Extract JSON object from raw or reasoning-heavy LLM output."""
    if not text or not isinstance(text, str):
        return None
    cleaned = text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        brace_start = cleaned.find("{")
        brace_end = cleaned.rfind("}")
        if brace_start != -1 and brace_end > brace_start:
            cleaned = cleaned[brace_start : brace_end + 1]
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def request_ai_trading_decision(
    *,
    broker: Any,
    symbol: str,
    price: str,
    market_summary: dict[str, Any],
    provider_id: str | None = None,
    model: str | None = None,
    session_cfg: dict[str, Any] | None = None,
    work: str = "trading_advisor",
    cycle: int = 1,
) -> dict[str, Any]:
    """Request a bounded structured trading decision via the authorized TerminalBroker.

    Never includes credentials, account balances, or private keys in the prompt.
    Never falls back to direct urlopen; fails closed if broker is unavailable.
    """
    if broker is None:
        return {"status": "unavailable", "error": "broker_not_configured"}

    registry = getattr(broker, "registry", None)
    providers = getattr(registry, "providers", {}) if registry else {}
    if not providers:
        return {"status": "unavailable", "error": "no_authorized_providers"}

    pid = provider_id or next(iter(providers.keys()))
    profile = providers.get(pid)
    if profile is None or not getattr(profile, "enabled", False):
        return {"status": "unavailable", "error": "provider_not_authorized"}

    chosen_model = model or next(iter(getattr(profile, "models", {}).keys()), "azworxquant")
    output_param = getattr(profile, "output_token_parameter", "max_tokens")
    max_tokens = min(512, getattr(profile, "max_output_tokens", 512))

    safe_summary = {
        "symbol": symbol,
        "price": price,
        "trend": market_summary.get("trend", "neutral"),
        "volatility": market_summary.get("volatility", "normal"),
        "source": market_summary.get("source", "unknown"),
    }
    payload: dict[str, Any] = {
        "model": chosen_model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a quantitative trading analyst. Respond ONLY with a single JSON object "
                    'matching: {"decision":"BUY|SELL|HOLD","confidence":0.0-1.0,'
                    '"strategy":"S2","reason":"concise explanation"}.'
                ),
            },
            {
                "role": "user",
                "content": f"Analyze market observation: {json.dumps(safe_summary)}",
            },
        ],
        output_param: max_tokens,
    }
    if getattr(profile, "json_response_format", False):
        payload["response_format"] = {"type": "json_object"}
    if getattr(profile, "reasoning_effort", None) is not None:
        payload["reasoning_effort"] = profile.reasoning_effort

    cfg = session_cfg if session_cfg is not None else {
        "mode": "configured-external",
        "external_authorized": True,
        "paid_authorized": bool(getattr(broker, "paid_authorized", False)),
    }

    t0 = time.monotonic()
    try:
        raw_resp = broker(
            pid,
            profile.chat_path,
            json.dumps(payload),
            session_cfg=cfg,
            work=work,
            cycle=cycle,
        )
    except Exception as exc:
        err_msg = str(exc)
        status = "rate_limited" if "rate_limit" in err_msg or "429" in err_msg else "error"
        return {"status": status, "error": err_msg}

    latency_ms = round((time.monotonic() - t0) * 1000, 1)
    choices = raw_resp.get("choices") if isinstance(raw_resp, dict) else None
    if not choices or not isinstance(choices, list):
        return {"status": "error", "error": "empty_choices", "latency_ms": latency_ms}

    msg = choices[0].get("message", {}) if isinstance(choices[0], dict) else {}
    content = msg.get("content") or msg.get("reasoning_content") or ""
    parsed = _extract_json_block(content)
    if parsed is None:
        return {"status": "error", "error": "malformed_json_output", "latency_ms": latency_ms}

    try:
        proposal = AIDecisionProposal.model_validate(parsed)
    except ValidationError:
        return {"status": "error", "error": "schema_validation_failed", "latency_ms": latency_ms}

    return {
        "status": "ok",
        "proposal": proposal.model_dump(),
        "provider_id": pid,
        "model": raw_resp.get("model", chosen_model),
        "usage": raw_resp.get("usage", {}),
        "latency_ms": latency_ms,
    }
