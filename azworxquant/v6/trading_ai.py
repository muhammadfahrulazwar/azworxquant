"""Bounded, capability-aware AI strategy & trading decision advisor.

All inference is routed exclusively through the authorized TerminalBroker,
preserving provider-bound credentials, gateway-managed routing, Path-based
work directories, session budgets, raw response decoding, and durable SQLite
usage accounting in jobs.sqlite.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import time
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from azworxquant.v6.ai_gateway import AttemptError
from azworxquant.v6.terminal_broker import accounting_history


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


def _build_session_cfg(broker: Any, profile: Any) -> dict[str, Any]:
    """Build complete session_cfg required by TerminalBroker.reserve."""
    reg_limits = getattr(getattr(broker, "registry", None), "limits", None)
    prof_limits = getattr(profile, "limits", None)
    req_budget = min(
        getattr(reg_limits, "requests", 7),
        getattr(prof_limits, "requests", 7),
    )
    tok_budget = min(
        getattr(reg_limits, "tokens", 4096),
        getattr(prof_limits, "tokens", 4096),
    )
    cost_budget = min(
        getattr(reg_limits, "spend_nano_usd", 0),
        getattr(prof_limits, "spend_nano_usd", 0),
    )
    return {
        "mode": "configured-external",
        "external_authorized": True,
        "paid_authorized": bool(getattr(broker, "paid_authorized", False)),
        "request_budget": req_budget,
        "provider_request_budget": getattr(prof_limits, "requests", req_budget),
        "token_budget": tok_budget,
        "cost_budget": cost_budget,
    }


def request_ai_trading_decision(
    *,
    broker: Any,
    work_dir: Path,
    symbol: str,
    price: str,
    market_summary: dict[str, Any],
    provider_id: str | None = None,
    model: str | None = None,
    session_cfg: dict[str, Any] | None = None,
    cycle: int | None = None,
) -> dict[str, Any]:
    """Request a bounded structured trading decision via the authorized TerminalBroker.

    - Requires a real Path `work_dir` (writes durable reservations to `work_dir.parent / 'jobs.sqlite'`).
    - Decodes raw bytes returned by TerminalBroker.
    - Uses gateway-managed routing (`profile.default_model` / `broker.routes`).
    - Returns durable accounting history alongside the validated proposal.
    """
    if broker is None:
        return {"status": "unavailable", "error": "broker_not_configured"}
    if not isinstance(work_dir, Path):
        return {"status": "error", "error": "invalid_work_dir"}

    work_dir.mkdir(parents=True, exist_ok=True)
    registry = getattr(broker, "registry", None)
    providers = getattr(registry, "providers", {}) if registry else {}
    if not providers:
        return {"status": "unavailable", "error": "no_authorized_providers"}

    pid = provider_id or next(iter(providers.keys()))
    profile = providers.get(pid)
    if profile is None or not getattr(profile, "enabled", False):
        return {"status": "unavailable", "error": "provider_not_authorized"}

    # Gateway-managed routing: prefer explicit model if in profile.models, else profile.default_model
    profile_models = getattr(profile, "models", {}) or {}
    if model and model in profile_models:
        chosen_model = model
    else:
        chosen_model = getattr(profile, "default_model", None) or next(iter(profile_models.keys()), "")
    if not chosen_model:
        return {"status": "unavailable", "error": "no_authorized_model"}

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

    cfg = session_cfg if session_cfg is not None else _build_session_cfg(broker, profile)
    call_cycle = cycle if cycle is not None else int(time.time() * 1000)

    t0 = time.monotonic()
    try:
        raw_bytes = broker(
            pid,
            profile.chat_path,
            json.dumps(payload),
            session_cfg=cfg,
            work=work_dir,
            cycle=call_cycle,
        )
    except AttemptError as exc:
        code = str(exc)
        return {"status": "error", "error": code if re.fullmatch(r"[a-z0-9_]{1,64}", code) else "broker_request_failed"}
    except Exception:
        return {"status": "error", "error": "broker_request_failed"}

    latency_ms = round((time.monotonic() - t0) * 1000, 1)
    try:
        if isinstance(raw_bytes, (bytes, bytearray)):
            raw_resp = json.loads(raw_bytes.decode("utf-8"))
        elif isinstance(raw_bytes, dict):
            raw_resp = raw_bytes
        else:
            return {"status": "error", "error": "invalid_raw_response_type", "latency_ms": latency_ms}
    except Exception:
        return {"status": "error", "error": "response_decode_failed", "latency_ms": latency_ms}

    choices = raw_resp.get("choices") if isinstance(raw_resp, dict) else None
    if not choices or not isinstance(choices, list):
        return {"status": "error", "error": "empty_choices", "latency_ms": latency_ms}

    choice = choices[0] if isinstance(choices[0], dict) else {}
    if choice.get("finish_reason", "stop") != "stop":
        return {"status": "error", "error": "response_not_complete", "latency_ms": latency_ms}
    msg = choice.get("message", {})
    content = msg.get("content", "") if isinstance(msg, dict) else ""
    parsed = _extract_json_block(content)
    if parsed is None:
        return {"status": "error", "error": "malformed_json_output", "latency_ms": latency_ms}

    try:
        proposal = AIDecisionProposal.model_validate(parsed)
    except ValidationError:
        return {"status": "error", "error": "schema_validation_failed", "latency_ms": latency_ms}

    db_path = work_dir.parent / "jobs.sqlite"
    acct_rows = accounting_history(db_path, work_dir.name) if db_path.exists() else []
    latest_accounting = acct_rows[-1] if acct_rows else {}
    returned_model = latest_accounting.get("returned_model")
    if not returned_model or latest_accounting.get("usage_state") != "reconciled":
        return {"status": "error", "error": "unverified_model_or_usage", "latency_ms": latency_ms}

    return {
        "status": "ok",
        "proposal": proposal.model_dump(),
        "provider_id": pid,
        "model": returned_model,
        "decision_source": "external-mock" if getattr(broker, "mock", False) else "external-ai",
        "usage": raw_resp.get("usage", {}),
        "accounting": latest_accounting,
        "latency_ms": latency_ms,
    }
