"""Provider-neutral AI adapter with strict security, budget, and fallback controls."""

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import socket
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
    role_models: dict[str, str] = field(default_factory=dict)
    max_context_tokens: int = 2048
    max_output_tokens: int = 256
    request_budget: int = 20
    timeout_seconds: float = 10.0
    max_retries: int = 1
    fallback_policy: str = "deterministic"
    external_inference_enabled: bool = False
    paid_usage_permitted: bool = False
    non_loopback_approved: bool = False
    api_key_env_var: str = "AZWORX_AI_API_KEY"

    def __post_init__(self) -> None:
        if self.provider_name not in SUPPORTED_PROVIDERS:
            raise ValueError(f"unsupported provider: {self.provider_name}")
        if self.max_context_tokens <= 0 or self.max_output_tokens <= 0:
            raise ValueError("token limits must be positive")
        if self.request_budget < 0 or self.timeout_seconds <= 0 or self.max_retries < 0:
            raise ValueError("invalid budget, timeout, or retry configuration")
        validate_endpoint_url(self.api_base_url, non_loopback_approved=self.non_loopback_approved)

    def resolved_model(self, role: str) -> str:
        return self.role_models.get(role) or self.default_model

    def public_summary(self) -> dict:
        """Return sanitized config safe for logs and static dashboard HTML (never includes secrets)."""
        return {
            "provider_name": self.provider_name,
            "api_base_url": self.api_base_url,
            "default_model": self.default_model or "(unset)",
            "role_models": {k: (v or self.default_model or "(unset)") for k, v in self.role_models.items()},
            "max_context_tokens": self.max_context_tokens,
            "max_output_tokens": self.max_output_tokens,
            "request_budget": self.request_budget,
            "timeout_seconds": self.timeout_seconds,
            "fallback_policy": self.fallback_policy,
            "external_inference_enabled": self.external_inference_enabled,
            "paid_usage_permitted": self.paid_usage_permitted,
            "non_loopback_approved": self.non_loopback_approved,
            "api_key_configured": bool(os.environ.get(self.api_key_env_var, "").strip()),
        }


def validate_endpoint_url(url: str, *, non_loopback_approved: bool = False) -> urllib.parse.ParseResult:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError(f"invalid API base URL: {url}")
    if parsed.hostname not in LOOPBACK_HOSTS and not non_loopback_approved:
        raise ValueError(f"non-loopback endpoint requires explicit approval: {parsed.hostname}")
    return parsed


def load_ai_config(path: Path) -> AIProviderConfig:
    data = json.loads(path.read_text(encoding="utf-8"))
    return AIProviderConfig(**data)


def redact_secret(text: str, secret: str | None) -> str:
    if secret and len(secret) >= 4:
        return text.replace(secret, "[REDACTED]")
    return text


def sanitize_context(context: dict) -> dict:
    """Strip holdout outcomes, file paths, and potential secrets before external inference."""
    rec = context.get("record", {})
    obs = rec.get("observe", {})
    return {
        "strategy": context.get("strategy"),
        "dataset": str(context.get("dataset", ""))[:16],
        "observation_run": obs.get("run"),
        "structures_count": obs.get("structures", 0),
        "prediction": obs.get("prediction", {}),
        "prior_episode_count": len(context.get("prior_episodes", [])),
    }


class UniversalAIProvider:
    """OpenAI-compatible & gateway-neutral council provider with deterministic fallback."""

    def __init__(self, config: AIProviderConfig | None = None, *, opener=None) -> None:
        self.config = config or AIProviderConfig()
        self.provider_id = f"universal:{self.config.provider_name}"
        self._fallback = OfflineRuleCouncilProvider()
        self._opener = opener or urllib.request.build_opener(_NoRedirectHandler())
        self.requests_used = 0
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
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            msg = redact_secret(str(exc), secret)
            if exc.code in (401, 403):
                raise RuntimeError(f"auth_error:{exc.code}:{msg}") from exc
            if exc.code == 429:
                raise RuntimeError(f"rate_limit:{exc.code}:{msg}") from exc
            raise RuntimeError(f"http_error:{exc.code}:{msg}") from exc
        except (TimeoutError, socket.timeout) as exc:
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

    def synthesize(self, role: str, context: dict) -> dict:
        """Execute bounded AI inference if authorized, else fall back deterministically."""
        model = self.config.resolved_model(role)
        if (
            self.config.provider_name == "offline-deterministic"
            or not self.config.external_inference_enabled
            or not model
        ):
            return self._fallback_opinion(role, context, "policy_or_model_unset")

        if self.requests_used >= self.config.request_budget:
            self.errors.append({"role": role, "classification": "budget_exhausted"})
            return self._fallback_opinion(role, context, "budget_exhausted")

        sanitized = sanitize_context(context)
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
                content = resp["choices"][0]["message"]["content"]
                parsed = json.loads(content)
                opinion = {
                    "role": role,
                    "provider": f"{self.provider_id}:{model}",
                    "summary": str(parsed["summary"]),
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
            "errors": list(self.errors),
        }
