"""Provider-neutral AI adapter with strict fail-closed security, budget, and fallback controls."""

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request

from azworxquant.v6.learning import OfflineRuleCouncilProvider, validate_council_opinion

SUPPORTED_PROVIDERS = frozenset({
    "9router",
    "openrouter",
    "openai-compatible",
    "local-inference",
    "offline-deterministic",
})
LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError(f"untrusted HTTP redirect blocked ({code})")


@dataclass(frozen=True)
class AIProviderConfig:
    provider_name: str = "9router"
    api_base_url: str = "http://localhost:20128/v1"
    default_model: str = ""
    allowed_models: list[str] = field(default_factory=list)
    free_models: list[str] = field(default_factory=list)
    role_models: dict[str, str] = field(default_factory=dict)
    max_context_tokens: int = 2048
    max_output_tokens: int = 256
    max_total_tokens: int = 16384
    max_response_bytes: int = 65536
    request_budget: int = 20
    timeout_seconds: float = 10.0
    max_retries: int = 1
    fallback_policy: str = "deterministic"
    external_inference_enabled: bool = False
    paid_usage_permitted: bool = False
    non_loopback_approved: bool = False
    authorized_synthetic_only: bool = True
    api_key_env_var: str = "AZWORX_AI_API_KEY"

    def __post_init__(self) -> None:
        if self.provider_name not in SUPPORTED_PROVIDERS:
            raise ValueError(f"unsupported provider: {self.provider_name}")
        if (
            self.max_context_tokens <= 0
            or self.max_output_tokens <= 0
            or self.max_total_tokens <= 0
            or self.max_response_bytes <= 0
        ):
            raise ValueError("token and response limits must be positive")
        if self.request_budget < 0 or self.timeout_seconds <= 0 or not (0 <= self.max_retries <= 3):
            raise ValueError("invalid budget, timeout, or retry configuration")
        validate_endpoint_url(self.api_base_url, non_loopback_approved=self.non_loopback_approved)

    def resolved_model(self, role: str) -> str:
        return self.role_models.get(role) or self.default_model

    def model_cost_tier(self, model: str) -> str:
        return "free" if model in self.free_models else "paid_or_unknown"

    def public_summary(self) -> dict:
        """Return sanitized config safe for logs and static dashboard HTML (never includes secrets)."""
        return {
            "provider_name": self.provider_name,
            "api_base_url": self.api_base_url,
            "default_model": self.default_model or "(unset)",
            "allowed_models": list(self.allowed_models),
            "free_models": list(self.free_models),
            "role_models": {k: (v or self.default_model or "(unset)") for k, v in self.role_models.items()},
            "max_context_tokens": self.max_context_tokens,
            "max_output_tokens": self.max_output_tokens,
            "max_total_tokens": self.max_total_tokens,
            "max_response_bytes": self.max_response_bytes,
            "request_budget": self.request_budget,
            "timeout_seconds": self.timeout_seconds,
            "fallback_policy": self.fallback_policy,
            "external_inference_enabled": self.external_inference_enabled,
            "paid_usage_permitted": self.paid_usage_permitted,
            "non_loopback_approved": self.non_loopback_approved,
            "authorized_synthetic_only": self.authorized_synthetic_only,
            "api_key_configured": bool(os.environ.get(self.api_key_env_var, "").strip()),
        }


def validate_endpoint_url(url: str, *, non_loopback_approved: bool = False) -> urllib.parse.ParseResult:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError(f"invalid API base URL: {url}")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("credentials embedded in endpoint URL are forbidden")
    if parsed.hostname not in LOOPBACK_HOSTS:
        if not non_loopback_approved:
            raise ValueError(f"non-loopback endpoint requires explicit approval: {parsed.hostname}")
        if parsed.scheme != "https":
            raise ValueError(f"approved remote endpoint must use HTTPS: {parsed.hostname}")
    return parsed


def load_ai_config(path: Path) -> AIProviderConfig:
    data = json.loads(path.read_text(encoding="utf-8"))
    return AIProviderConfig(**data)


def redact_secret(text: str, secret: str | None) -> str:
    if secret and len(secret) >= 4:
        return text.replace(secret, "[REDACTED]")
    return text


def sanitize_context(context: dict, *, authorized_synthetic_only: bool = True) -> dict:
    """Strip holdout outcomes, file paths, and enforce synthetic-only transmission."""
    rec = context.get("record", {})
    obs = rec.get("observe", {})
    is_synthetic = rec.get("propose", {}).get("status") == "unvalidated" or bool(
        context.get("synthetic_authorized", True)
    )
    if authorized_synthetic_only and not is_synthetic:
        raise ValueError("private or non-synthetic evidence cannot be transmitted to external AI")
    return {
        "strategy": context.get("strategy"),
        "dataset": str(context.get("dataset", ""))[:16],
        "observation_run": obs.get("run"),
        "structures_count": obs.get("structures", 0),
        "prediction": obs.get("prediction", {}),
        "prior_episode_count": len(context.get("prior_episodes", [])),
    }


class UniversalAIProvider:
    """OpenAI-compatible & gateway-neutral council provider with fail-closed policy enforcement."""

    def __init__(self, config: AIProviderConfig | None = None, *, opener=None) -> None:
        self.config = config or AIProviderConfig()
        self.provider_id = f"universal:{self.config.provider_name}"
        self._fallback = OfflineRuleCouncilProvider()
        self._opener = opener or urllib.request.build_opener(_NoRedirectHandler())
        self.requests_used = 0
        self.tokens_used = 0
        self.errors: list[dict] = []

    def _api_key(self) -> str:
        return os.environ.get(self.config.api_key_env_var, "").strip()

    def _http_json(self, path: str, *, method: str = "GET", body: dict | None = None) -> dict:
        validate_endpoint_url(self.config.api_base_url, non_loopback_approved=self.config.non_loopback_approved)
        url = self.config.api_base_url.rstrip("/") + path
        headers = {"Accept": "application/json"}
        secret = self._api_key()
        if secret:
            headers["Authorization"] = f"Bearer {secret}"
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with self._opener.open(req, timeout=self.config.timeout_seconds) as resp:
                raw = resp.read(self.config.max_response_bytes + 1)
                if len(raw) > self.config.max_response_bytes:
                    raise ValueError("response_too_large")
                return json.loads(redact_secret(raw.decode("utf-8"), secret))
        except urllib.error.HTTPError as exc:
            msg = redact_secret(str(exc), secret)
            if exc.code in (401, 403):
                raise RuntimeError(f"auth_error:{exc.code}:{msg}") from exc
            if exc.code == 429:
                raise RuntimeError(f"rate_limit:{exc.code}:{msg}") from exc
            raise RuntimeError(f"http_error:{exc.code}:{msg}") from exc
        except TimeoutError as exc:
            raise TimeoutError("timeout") from exc
        except urllib.error.URLError as exc:
            reason = redact_secret(str(exc.reason), secret)
            if "timed out" in reason.lower():
                raise TimeoutError("timeout") from exc
            raise ConnectionError(f"unreachable:{reason}") from exc

    def discover_models(self) -> dict:
        """Discover models from /models without spending inference budget."""
        try:
            payload = self._http_json("/models")
            models = [m["id"] for m in payload.get("data", []) if isinstance(m, dict) and "id" in m]
            return {"ok": True, "models": models, "error": None}
        except Exception as exc:
            err = redact_secret(str(exc), self._api_key())
            self.errors.append({"stage": "discover_models", "error": err})
            return {"ok": False, "models": [], "error": err}

    def health_check(self) -> dict:
        disc = self.discover_models()
        return {
            "provider": self.config.provider_name,
            "api_base_url": self.config.api_base_url,
            "reachable": disc["ok"],
            "models_count": len(disc["models"]),
            "error": disc["error"],
        }

    def _authorize_inference(self, model: str) -> str | None:
        if self.config.provider_name == "offline-deterministic" or not self.config.external_inference_enabled:
            return "external_inference_disabled"
        if not model:
            return "model_unset"
        if not self.config.allowed_models or model not in self.config.allowed_models:
            return "model_not_allowlisted"
        if self.config.model_cost_tier(model) != "free" and not self.config.paid_usage_permitted:
            return "paid_or_unknown_model_blocked"
        if self.requests_used >= self.config.request_budget:
            return "budget_exhausted"
        if self.tokens_used + self.config.max_output_tokens > self.config.max_total_tokens:
            return "token_budget_exhausted"
        return None

    def synthesize(self, role: str, context: dict) -> dict:
        """Execute bounded AI inference if fail-closed checks pass, else fall back deterministically."""
        model = self.config.resolved_model(role)
        block_reason = self._authorize_inference(model)
        if block_reason is not None:
            if block_reason not in ("external_inference_disabled", "model_unset"):
                self.errors.append({"role": role, "classification": block_reason})
            return self._fallback_opinion(role, context, block_reason)

        try:
            sanitized = sanitize_context(
                context, authorized_synthetic_only=self.config.authorized_synthetic_only
            )
        except ValueError as exc:
            self.errors.append({"role": role, "classification": "private_evidence_blocked"})
            return self._fallback_opinion(role, context, str(exc))

        payload = {
            "model": model,
            "max_tokens": self.config.max_output_tokens,
            "temperature": 0,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        f"You are {role} in an offline-first quantitative research council. "
                        "Reply ONLY with JSON containing keys: summary (string) and limits_mutable (false)."
                    ),
                },
                {"role": "user", "content": json.dumps(sanitized)[: self.config.max_context_tokens * 4]},
            ],
        }

        last_err = "unknown"
        for _attempt in range(self.config.max_retries + 1):
            if self.requests_used >= self.config.request_budget:
                last_err = "budget_exhausted"
                break
            self.requests_used += 1
            try:
                resp = self._http_json("/chat/completions", method="POST", body=payload)
                usage = resp.get("usage", {})
                self.tokens_used += int(usage.get("total_tokens", self.config.max_output_tokens))
                content = resp["choices"][0]["message"]["content"]
                parsed = json.loads(content)
                opinion = {
                    "role": role,
                    "provider": f"{self.provider_id}:{model}",
                    "summary": redact_secret(str(parsed["summary"]), self._api_key()),
                    "prior_episode_count": sanitized["prior_episode_count"],
                    "limits_mutable": parsed["limits_mutable"],
                }
                return validate_council_opinion(opinion)
            except TimeoutError:
                last_err = "timeout"
            except (KeyError, IndexError, TypeError, json.JSONDecodeError, ValueError) as exc:
                last_err = f"invalid_response:{redact_secret(str(exc), self._api_key())}"
            except Exception as exc:
                last_err = redact_secret(str(exc), self._api_key())
                if last_err.startswith("auth_error"):
                    break

        self.errors.append({"role": role, "classification": last_err})
        return self._fallback_opinion(role, context, last_err)

    def _fallback_opinion(self, role: str, context: dict, reason: str) -> dict:
        if self.config.fallback_policy != "deterministic":
            raise RuntimeError(f"AI inference failed ({reason}) and fallback disabled")
        opinion = self._fallback.synthesize(role, context)
        opinion["fallback_reason"] = reason
        return opinion

    def usage_report(self) -> dict:
        return {
            "provider": self.config.provider_name,
            "requests_used": self.requests_used,
            "budget_remaining": max(0, self.config.request_budget - self.requests_used),
            "tokens_used": self.tokens_used,
            "token_budget_remaining": max(0, self.config.max_total_tokens - self.tokens_used),
            "errors": list(self.errors),
        }
