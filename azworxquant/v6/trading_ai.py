"""Bounded, capability-aware AI strategy & trading decision advisor.

Integrates with the existing TerminalBroker / 9Router gateway configuration
without duplicating provider sessions or leaking credentials.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any, Literal
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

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
    # Strip markdown code fences if present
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
    base_url: str,
    api_key: str,
    model: str,
    symbol: str,
    price: str,
    market_summary: dict[str, Any],
    timeout: float = 10.0,
    max_tokens: int = 512,
    transport: Any = None,
) -> dict[str, Any]:
    """Request a bounded structured trading decision from the configured OpenAI-compatible gateway.

    Never includes credentials, account balances, or private keys in the prompt.
    Handles rate limits, unavailable routes, truncated responses, reasoning-heavy outputs,
    malformed JSON, and schema validation failures.
    """
    if not api_key:
        return {"status": "unavailable", "error": "missing_gateway_secret"}
    if not base_url:
        return {"status": "unavailable", "error": "missing_gateway_url"}

    endpoint = base_url.rstrip("/") + "/chat/completions"
    safe_summary = {
        "symbol": symbol,
        "price": price,
        "trend": market_summary.get("trend", "neutral"),
        "volatility": market_summary.get("volatility", "normal"),
        "source": market_summary.get("source", "unknown"),
    }
    payload = {
        "model": model or "azworxquant",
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
        "max_tokens": max_tokens,
        "temperature": 0.1,
    }

    t0 = time.monotonic()
    try:
        if transport is not None:
            raw_resp = transport(endpoint, payload, api_key, timeout)
        else:
            req = Request(
                endpoint,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}",
                },
                method="POST",
            )
            with urlopen(req, timeout=timeout) as resp:
                raw_resp = json.loads(resp.read().decode("utf-8"))
    except HTTPError as exc:
        code = getattr(exc, "code", 500)
        if code == 429:
            return {"status": "rate_limited", "error": "rate_limit_exceeded", "http_status": 429}
        return {"status": "error", "error": f"gateway_http_{code}", "http_status": code}
    except (URLError, TimeoutError, OSError) as exc:
        return {"status": "unavailable", "error": f"gateway_unreachable: {exc}"}
    except Exception as exc:
        return {"status": "error", "error": f"gateway_error: {exc}"}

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
        "model": raw_resp.get("model", model or "azworxquant"),
        "usage": raw_resp.get("usage", {}),
        "latency_ms": latency_ms,
    }
