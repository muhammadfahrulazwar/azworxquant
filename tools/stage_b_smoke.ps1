<#
.SYNOPSIS
Interactive Stage B smoke test launcher using the trusted TerminalBroker.
Prompts for operator pricing confirmation and hidden API key, executes exactly
one structured-output inference attempt, and clears the credential afterward.
#>
[CmdletBinding()]
param(
    [string]$Endpoint = "http://127.0.0.1:20128/v1",
    [string]$Model = "oc/deepseek-v4.1-flash-free",
    [int]$MaxOutputTokens = 2048,
    [int]$TotalTokenBudget = 4096
)

$ErrorActionPreference = "Stop"

Write-Host "=== AzworxQuant Stage B Bounded Smoke Test ===" -ForegroundColor Cyan
Write-Host "Endpoint : $Endpoint"
Write-Host "Model    : $Model"
Write-Host "Limits   : 1 attempt, $MaxOutputTokens max output tokens, $TotalTokenBudget total tokens, no retries/fallback"

$pricingConfirm = Read-Host "Confirm verified pricing tier (free/paid) and cost budget in USD (e.g. 'free 0')"
if ([string]::IsNullOrWhiteSpace($pricingConfirm)) {
    throw "Pricing confirmation is required. Aborting."
}
$parts = $pricingConfirm.Trim().Split(" ", [System.StringSplitOptions]::RemoveEmptyEntries)
$tier = $parts[0].ToLowerInvariant()
if ($tier -notin @("free", "paid")) {
    throw "Pricing tier must be 'free' or 'paid'. Aborting."
}
$costUsd = if ($parts.Count -ge 2) { [decimal]$parts[1] } else { [decimal]0 }
$costNanoUsd = [int64]($costUsd * 1000000000)

$secureKey = Read-Host "Enter 9Router API key (hidden)" -AsSecureString
$bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureKey)
try {
    $plainKey = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)
    if ([string]::IsNullOrWhiteSpace($plainKey)) {
        throw "Empty API key. Aborting."
    }
    $env:AQ_STAGE_B_KEY = $plainKey
    $env:AQ_STAGE_B_ENDPOINT = $Endpoint
    $env:AQ_STAGE_B_MODEL = $Model
    $env:AQ_STAGE_B_TIER = $tier
    $env:AQ_STAGE_B_COST_NANO = "$costNanoUsd"
    $env:AQ_STAGE_B_MAX_OUT = "$MaxOutputTokens"
    $env:AQ_STAGE_B_MAX_TOK = "$TotalTokenBudget"

    $pyCode = @'
import json, os, tempfile, time
from pathlib import Path
from azworxquant.v6.ai_gateway import strict_json
from azworxquant.v6.terminal_broker import TerminalBroker

endpoint = os.environ["AQ_STAGE_B_ENDPOINT"].rstrip("/")
base_origin = endpoint[:-3] if endpoint.endswith("/v1") else endpoint
model = os.environ["AQ_STAGE_B_MODEL"]
tier = os.environ["AQ_STAGE_B_TIER"]
cost_nano = int(os.environ["AQ_STAGE_B_COST_NANO"])
max_out = int(os.environ["AQ_STAGE_B_MAX_OUT"])
max_tok = int(os.environ["AQ_STAGE_B_MAX_TOK"])
secret = os.environ["AQ_STAGE_B_KEY"]

config = {
    "mode": "free-only" if tier == "free" else "budget-controlled",
    "limits": {"requests": 1, "tokens": max_tok, "spend_nano_usd": cost_nano},
    "providers": {
        "9router": {
            "enabled": True,
            "execution": "local",
            "origin": base_origin,
            "chat_path": "/v1/chat/completions",
            "api_key_env_var": "AQ_STAGE_B_KEY",
            "capabilities": ["structured_output"],
            "json_response_format": True,
            "max_output_tokens": max_out,
            "max_context_tokens": max_tok,
            "max_response_bytes": 65536,
            "limits": {"requests": 1, "tokens": max_tok, "spend_nano_usd": cost_nano},
            "models": {
                model: {
                    "tier": tier,
                    "input_nano_usd_per_token": 0,
                    "output_nano_usd_per_token": 0,
                }
            },
        }
    },
    "routes": {"smoke": [{"provider": "9router", "model": model}]},
}

broker = TerminalBroker(config, {"9router": secret}, paid_authorized=(tier == "paid"))
session_cfg = {
    "mode": "configured-external",
    "external_authorized": True,
    "paid_authorized": (tier == "paid"),
    "request_budget": 1,
    "provider_request_budget": 1,
    "token_budget": max_tok,
    "cost_budget": cost_nano,
}
body = json.dumps({
    "model": model,
    "max_tokens": max_out,
    "response_format": {"type": "json_object"},
    "messages": [
        {"role": "system", "content": "Return a JSON object with key 'status' set to 'ok' and 'synthetic' set to true."},
        {"role": "user", "content": "Synthetic development smoke test. Respond with JSON only."},
    ],
}).encode("utf-8")

with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp) / "stage_b_job"
    work.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    raw = broker("9router", "/v1/chat/completions", body, session_cfg=session_cfg, work=work, cycle=1)
    latency = round(time.monotonic() - t0, 3)

resp = strict_json(raw)
content = resp["choices"][0]["message"]["content"]
parsed = strict_json(content.encode("utf-8"))
print(json.dumps({
    "execution_mode": "external-mock" if broker.mock else "external-ai",
    "model": resp.get("model", model),
    "latency_seconds": latency,
    "usage": resp.get("usage"),
    "cost_nano_usd": cost_nano,
    "structured_output_valid": isinstance(parsed, dict),
    "parsed": parsed,
}, indent=2))
'@

    uv run --offline --locked python -c $pyCode
}
finally {
    if ($bstr -ne [IntPtr]::Zero) {
        [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
    Remove-Item Env:AQ_STAGE_B_KEY -ErrorAction SilentlyContinue
    Remove-Item Env:AQ_STAGE_B_ENDPOINT -ErrorAction SilentlyContinue
    Remove-Item Env:AQ_STAGE_B_MODEL -ErrorAction SilentlyContinue
    Remove-Item Env:AQ_STAGE_B_TIER -ErrorAction SilentlyContinue
    Remove-Item Env:AQ_STAGE_B_COST_NANO -ErrorAction SilentlyContinue
    Remove-Item Env:AQ_STAGE_B_MAX_OUT -ErrorAction SilentlyContinue
    Remove-Item Env:AQ_STAGE_B_MAX_TOK -ErrorAction SilentlyContinue
}
