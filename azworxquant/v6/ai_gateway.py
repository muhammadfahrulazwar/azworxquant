"""Versioned, synthetic-only research gateway and OpenAI-compatible adapter."""

from collections.abc import Mapping
from concurrent.futures import Future
from dataclasses import dataclass
import http.client
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import socket
import threading
from time import perf_counter
from types import MappingProxyType
from typing import Protocol
from urllib.parse import urlsplit

from azworxquant.v6.ai_provider import APPROVED_SYNTHETIC_FIXTURE_HASHES, LOOPBACK_HOSTS
from azworxquant.v6.learning import OfflineRuleCouncilProvider

ROLES = (
    "MacroAnalyst", "StructureAnalyst", "PredictionAnalyst", "RiskReviewer",
    "ChallengerProposer", "Evaluator", "ReflectionArchivist",
)
CAPABILITIES = frozenset({"chat", "structured_output", "embedding", "decision"})
MODES = ("offline", "free-only", "subscription-allowed", "budget-controlled")
SYSTEM_ONE_ORIGIN = "https://opencode.ai/inference/go/systemone/v1"
SYSTEM_ONE_MODELS = {"jev-1.14": "jev-1.14.0"}
DECISIONS = ("needs_review", "abstain")
TIERS = ("free", "subscription", "paid", "unknown")
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/@-]{0,127}")
PATH = re.compile(r"(?:/[A-Za-z0-9_-]+)+")
TRANSIENT = frozenset({"timeout", "unreachable", "http_502", "http_503", "http_504"})


def strict_json(value):
    def pairs(items):
        result = dict(items)
        if len(result) != len(items):
            raise ValueError("duplicate JSON fields")
        return result

    def invalid(_):
        raise ValueError("invalid JSON number")

    return json.loads(value, object_pairs_hook=pairs, parse_constant=invalid)


def identifier(value):
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ValueError("invalid identifier")
    return value


def integer(value, minimum=0, maximum=10**12):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError("integer outside supported limits")
    return value


def boolean(value):
    if type(value) is not bool:
        raise ValueError("expected boolean")
    return value


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required) | set(optional):
        raise ValueError("missing or unsupported configuration fields")


def endpoint(value, local, remote_approved):
    if (not isinstance(value, str) or len(value) > 512
            or any(c in value for c in "? #@%\\") or not value.isascii()
            or any(ord(c) < 33 for c in value)):
        raise ValueError("invalid API base URL")
    parts = urlsplit(value)
    host = parts.hostname
    if not host or parts.username is not None or parts.port == 0 or parts.netloc.endswith(":"):
        raise ValueError("invalid API origin")
    if parts.path and not PATH.fullmatch(parts.path.rstrip("/")):
        raise ValueError("invalid API base path")
    if local:
        if host not in LOOPBACK_HOSTS or parts.scheme not in ("http", "https"):
            raise ValueError("local gateways require an explicit loopback origin")
    else:
        if parts.scheme != "https" or not remote_approved or host in LOOPBACK_HOSTS:
            raise ValueError("remote gateway requires explicit HTTPS approval")
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            labels = host.split(".")
            if len(labels) < 2 or not labels[-1].isalpha() or not all(
                re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels
            ):
                raise ValueError("invalid remote hostname") from None
        else:
            if not address.is_global or address.is_multicast:
                raise ValueError("non-public remote IP")
    return parts


@dataclass(frozen=True)
class Limits:
    requests: int
    tokens: int
    spend_nano_usd: int = 0

    def __post_init__(self):
        integer(self.requests, maximum=10000)
        integer(self.tokens, maximum=10**8)
        integer(self.spend_nano_usd)


@dataclass(frozen=True)
class Pricing:
    tier: str
    fixed_nano_usd: int = 0
    max_nano_usd_per_token: int = 0
    subscription_requests: int = 0

    def __post_init__(self):
        if self.tier not in TIERS:
            raise ValueError("invalid billing tier")
        for amount in (self.fixed_nano_usd, self.max_nano_usd_per_token, self.subscription_requests):
            integer(amount, maximum=10**9)
        if self.tier == "paid":
            if not (self.fixed_nano_usd or self.max_nano_usd_per_token):
                raise ValueError("paid models require an authorized price bound")
        elif self.fixed_nano_usd or self.max_nano_usd_per_token:
            raise ValueError("prices require paid classification")
        if bool(self.subscription_requests) != (self.tier == "subscription"):
            raise ValueError("subscription requires a bounded request allowance")

    def estimate(self, tokens):
        if self.tier == "unknown":
            return None
        return self.fixed_nano_usd + self.max_nano_usd_per_token * tokens


@dataclass(frozen=True)
class ProviderProfile:
    id: str
    display_name: str
    protocol: str
    capabilities: tuple
    api_base_url: str
    api_key_env_var: str
    models: Mapping
    default_model: str
    limits: Limits
    enabled: bool = False
    execution: str = "remote"
    non_loopback_approved: bool = False
    authentication: str = "bearer"
    chat_path: str = "/chat/completions"
    models_path: str | None = None
    embedding_path: str = "/embeddings"
    embedding_dimensions: int = 0
    timeout_seconds: int = 10
    max_retries: int = 0
    max_context_tokens: int = 4096
    max_output_tokens: int = 256
    max_response_bytes: int = 65536
    json_response_format: bool = False
    model_identity_policy: str = "adapter-verified"

    def __post_init__(self):
        identifier(self.id)
        if (not isinstance(self.display_name, str) or not 1 <= len(self.display_name) <= 80
                or not self.display_name.isprintable()):
            raise ValueError("invalid provider display name")
        if self.protocol not in ("openai-compatible", "opencode-go-system-one") or self.authentication != "bearer":
            raise ValueError("unsupported protocol or authentication")
        if self.model_identity_policy != "adapter-verified":
            raise ValueError("unsupported model identity policy")
        if self.execution not in ("remote", "local"):
            raise ValueError("unsupported execution mode")
        for value in (self.enabled, self.non_loopback_approved, self.json_response_format):
            boolean(value)
        origin = endpoint(self.api_base_url, self.execution == "local", self.non_loopback_approved)
        if not isinstance(self.api_key_env_var, str) or not re.fullmatch(
            r"[A-Z_][A-Z0-9_]{0,79}", self.api_key_env_var
        ):
            raise ValueError("invalid credential environment reference")
        paths = (self.chat_path, self.embedding_path)
        if self.models_path is not None:
            paths += (self.models_path,)
        for path in paths:
            if not isinstance(path, str) or len(path) > 128 or not PATH.fullmatch(path):
                raise ValueError("invalid adapter path")
        capabilities = tuple(self.capabilities)
        if not capabilities or len(set(capabilities)) != len(capabilities) or set(capabilities) - CAPABILITIES:
            raise ValueError("unsupported capability")
        if self.protocol == "opencode-go-system-one":
            if (self.api_base_url.rstrip("/") != SYSTEM_ONE_ORIGIN or capabilities != ("decision",)
                    or self.chat_path != "/systemone" or self.models_path or self.json_response_format):
                raise ValueError("unsupported System One profile")
        elif origin.hostname == "opencode.ai" and origin.path.startswith("/inference/go"):
            if (capabilities != ("embedding",) or origin.path.rstrip("/") != "/inference/go/openai/v1"
                    or self.embedding_path != "/embeddings"):
                raise ValueError("OpenCode Go application traffic requires a supported decision or embedding contract")
        if "structured_output" in capabilities and "chat" not in capabilities:
            raise ValueError("structured output requires chat")
        if (self.protocol == "openai-compatible" and "decision" in capabilities
                and "structured_output" not in capabilities):
            raise ValueError("decision requires structured output")
        integer(self.embedding_dimensions, int("embedding" in capabilities), 4096)
        models = dict(self.models)
        if not models or self.default_model not in models or len(models) > 100:
            raise ValueError("default model must be allowlisted")
        for model, pricing in models.items():
            identifier(model)
            if not isinstance(pricing, Pricing):
                raise ValueError("invalid model pricing")
        if self.protocol == "opencode-go-system-one" and set(models) - SYSTEM_ONE_MODELS.keys():
            raise ValueError("System One model revision has no verified identity policy")
        integer(self.timeout_seconds, 1, 60)
        integer(self.max_retries, 0, 3)
        integer(self.max_context_tokens, 256, 262144)
        integer(self.max_output_tokens, 1, 16384)
        integer(self.max_response_bytes, 256, 1048576)
        if not isinstance(self.limits, Limits):
            raise ValueError("invalid provider limits")
        object.__setattr__(self, "capabilities", capabilities)
        object.__setattr__(self, "models", MappingProxyType(models))


@dataclass(frozen=True)
class Route:
    provider: str
    model: str


@dataclass(frozen=True)
class Registry:
    mode: str
    limits: Limits
    providers: Mapping
    routes: Mapping

    def __post_init__(self):
        object.__setattr__(self, "providers", MappingProxyType(dict(self.providers)))
        object.__setattr__(self, "routes", MappingProxyType({k: tuple(v) for k, v in self.routes.items()}))

    def public_summary(self):
        return {
            "provider_name": "AI Gateway 2.0",
            "mode": self.mode,
            "external_inference_enabled": self.mode != "offline",
            "role_models": {r: " → ".join(f"{t.provider}/{t.model}" for t in chain)
                            for r, chain in self.routes.items()},
            "gateway_providers": [{
                "id": p.id, "name": p.display_name, "capabilities": list(p.capabilities),
                "enabled": p.enabled, "execution": p.execution,
                "models": {model: price.tier for model, price in p.models.items()},
                "availability": "unverified" if p.models_path else "manual-allowlist",
                "credential_configured": bool(os.environ.get(p.api_key_env_var, "").strip()),
            } for p in self.providers.values()],
        }


def parse_registry(raw):
    fields(raw, ("schema_version", "mode", "limits", "providers", "routes"))
    if type(raw["schema_version"]) is not int or raw["schema_version"] != 2 or raw["mode"] not in MODES:
        raise ValueError("unsupported gateway schema or mode")
    if not isinstance(raw["providers"], list) or not 1 <= len(raw["providers"]) <= 32:
        raise ValueError("invalid provider registry size")
    providers = {}
    key_references = set()
    for item in raw["providers"]:
        if not isinstance(item, dict) or not isinstance(item.get("models"), dict):
            raise ValueError("invalid provider profile")
        profile = ProviderProfile(**{
            **item, "limits": Limits(**item["limits"]),
            "models": {k: Pricing(**v) for k, v in item["models"].items()},
        })
        if profile.id in providers or profile.api_key_env_var in key_references:
            raise ValueError("duplicate provider ID or credential reference")
        providers[profile.id] = profile
        key_references.add(profile.api_key_env_var)
    fields(raw["routes"], ROLES)
    routes = {}
    for role, chain in raw["routes"].items():
        if not isinstance(chain, list) or not 1 <= len(chain) <= len(providers):
            raise ValueError("invalid route chain")
        candidates = []
        for item in chain:
            fields(item, ("provider",), ("model",))
            profile = providers.get(identifier(item["provider"]))
            if profile is None or "structured_output" not in profile.capabilities:
                raise ValueError("council route requires structured output")
            model = identifier(item.get("model", profile.default_model))
            if model not in profile.models or any(r.provider == profile.id for r in candidates):
                raise ValueError("unapproved model or repeated fallback provider")
            candidates.append(Route(profile.id, model))
        routes[role] = tuple(candidates)
    return Registry(raw["mode"], Limits(**raw["limits"]),
                    providers, routes)


def load_registry(path: Path):
    with path.open("rb") as handle:
        raw = handle.read(262145)
    if len(raw) > 262144:
        raise ValueError("gateway configuration too large")
    return parse_registry(strict_json(raw))


class AttemptError(Exception):
    """A fixed, safe-to-display transport or policy classification."""


class Transport(Protocol):
    def __call__(self, profile: ProviderProfile, path: str, secret: str, body: bytes | None) -> bytes: ...


def http_transport(profile, path, secret, body):
    parts = endpoint(profile.api_base_url, profile.execution == "local", profile.non_loopback_approved)
    if path not in (profile.chat_path, profile.embedding_path, profile.models_path) or not isinstance(path, str):
        raise AttemptError("adapter_path_blocked")
    port = parts.port or (443 if parts.scheme == "https" else 80)

    def connect(address, timeout, source_address=None):
        # Resolve once and connect to the checked numeric address. TLS still verifies the configured host.
        infos = socket.getaddrinfo(address[0], address[1], type=socket.SOCK_STREAM)
        addresses = [ipaddress.ip_address(info[4][0]) for info in infos]
        for ip in addresses:
            allowed = ip.is_loopback if profile.execution == "local" else ip.is_global and not ip.is_multicast
            if not allowed:
                raise AttemptError("network_destination_blocked")
        if not addresses:
            raise AttemptError("unreachable")
        return socket.create_connection((str(addresses[0]), address[1]), timeout, source_address)

    connection_type = http.client.HTTPSConnection if parts.scheme == "https" else http.client.HTTPConnection
    connection = connection_type(parts.hostname, port, timeout=profile.timeout_seconds)
    connection._create_connection = connect
    try:
        headers = {"Accept": "application/json"}
        if secret:
            headers["Authorization"] = f"Bearer {secret}"
        if body is not None:
            headers["Content-Type"] = "application/json"
        connection.request("GET" if body is None else "POST", parts.path.rstrip("/") + path,
                           body=body, headers=headers)
        response = connection.getresponse()
        if 300 <= response.status < 400:
            raise AttemptError("redirect_blocked")
        if response.status in (401, 403):
            raise AttemptError("authentication_failed")
        if response.status != 200:
            raise AttemptError(f"http_{response.status}")
        return response.read(profile.max_response_bytes + 1)
    except TimeoutError:
        raise AttemptError("timeout") from None
    except (OSError, http.client.HTTPException):
        raise AttemptError("unreachable") from None
    finally:
        connection.close()


@dataclass(frozen=True)
class ResearchInput:
    experiment_id: str
    dataset_sha256: str
    bars_count: int
    structures_count: int
    fills_count: int
    orders_denied_count: int

    def body(self):
        return {
            "bars_count": self.bars_count, "structures_count": self.structures_count,
            "fills_count": self.fills_count, "orders_denied_count": self.orders_denied_count,
        }


@dataclass(frozen=True)
class EmbeddingResult:
    model: str
    values: tuple[float, ...]


@dataclass(frozen=True)
class DecisionResult:
    model: str
    decision: str


class Adapter(Protocol):
    def request(self, capability: str, target: Route, role: str, evidence: ResearchInput) -> tuple[str, dict]: ...
    def decode(self, capability: str, model: str, response: dict): ...
    def usage_tokens(self, response: dict) -> int | None: ...


class OpenAICompatibleAdapter:
    def __init__(self, profile):
        self.profile = profile

    def request(self, capability, target, role, evidence):
        data = json.dumps(evidence.body(), separators=(",", ":"))
        if capability == "embedding":
            return self.profile.embedding_path, {
                "input": [data], "model": target.model, "dimensions": self.profile.embedding_dimensions,
                "encoding_format": "float",
            }
        instruction = (
            'Return a JSON object with exactly "decision": "needs_review" or "abstain".'
            if capability == "decision" else
            'Return a JSON object with exactly "summary" (1–30 words) and "limits_mutable": false.'
        )
        body = {
            "model": target.model, "max_tokens": self.profile.max_output_tokens,
            "messages": [{"role": "system", "content": f"Research only. Role: {role}. {instruction}"},
                         {"role": "user", "content": data}],
        }
        if self.profile.json_response_format:
            body["response_format"] = {"type": "json_object"}
        return self.profile.chat_path, body

    def usage_tokens(self, response):
        if "usage" in response:
            return integer(response["usage"]["total_tokens"], 0, 10**8)
        return None

    def decode(self, capability, model, response):
        if response["model"] != model:
            raise ValueError("model identity mismatch")
        if capability == "embedding":
            item, = response["data"]
            values = item["embedding"]
            if (type(item["index"]) is not int or item["index"] != 0 or not isinstance(values, list)
                    or len(values) != self.profile.embedding_dimensions
                    or any(type(x) not in (int, float) or not math.isfinite(x) for x in values)):
                raise ValueError("invalid embedding")
            return EmbeddingResult(model, tuple(map(float, values)))
        first = response["choices"][0]
        if first.get("finish_reason") != "stop":
            raise ValueError("incomplete chat response")
        result = strict_json(first["message"]["content"])
        if capability == "decision":
            fields(result, ("decision",))
            if result["decision"] not in DECISIONS:
                raise ValueError("invalid research decision")
            return DecisionResult(model, result["decision"])
        fields(result, ("summary", "limits_mutable"))
        summary = result["summary"]
        if (result["limits_mutable"] is not False or not isinstance(summary, str)
                or not summary.isprintable() or len(summary) > 512 or not 1 <= len(summary.split()) <= 30):
            raise ValueError("invalid council opinion")
        return summary


class SystemOneAdapter:
    """Documented OpenCode Go endpoint and TypeSafe Choice response."""

    def __init__(self, profile):
        self.profile = profile

    def request(self, capability, target, role, evidence):
        if capability != "decision":
            raise AttemptError("capability_unsupported")
        return self.profile.chat_path, {
            "model": target.model,
            "state": json.dumps(evidence.body(), separators=(",", ":")),
            "questions": {"research_review": {
                "type": "choice",
                "instructions": "Choose a research review status for this synthetic observation.",
                "criteria": {
                    "needs_review": "The synthetic observation warrants manual research review.",
                    "abstain": "The available information is insufficient to suggest review.",
                },
            }},
        }

    def usage_tokens(self, response):
        usage = response["usage"]
        return integer(integer(usage["input_tokens"]) + integer(usage["output_tokens"]), 0, 10**8)

    def decode(self, capability, model, response):
        if response["model"] != SYSTEM_ONE_MODELS[model]:
            raise ValueError("model identity mismatch")
        answers = response["answers"]
        fields(answers, ("research_review",))
        answer = answers["research_review"]
        fields(answer, ("type", "choice", "confidence", "probabilities"))
        if answer["type"] != "choice" or answer["choice"] not in DECISIONS:
            raise ValueError("invalid decision type or choice")
        probabilities = answer["probabilities"]
        fields(probabilities, DECISIONS)
        if any(type(n) not in (float, int) or not 0 <= n <= 1
               for n in [answer["confidence"], *probabilities.values()]):
            raise ValueError("invalid decision probability")
        if (not math.isclose(sum(probabilities.values()), 1.0, abs_tol=0.001)
                or probabilities[answer["choice"]] != max(probabilities.values())):
            raise ValueError("inconsistent decision probabilities")
        return DecisionResult(response["model"], answer["choice"])


ADAPTERS = {"openai-compatible": OpenAICompatibleAdapter, "opencode-go-system-one": SystemOneAdapter}


@dataclass
class Usage:
    attempts: int = 0
    successful: int = 0
    failed: int = 0
    reserved_tokens: int = 0
    reported_tokens: int = 0
    charged_tokens: int = 0
    estimated_nano_usd: int = 0
    overage: bool = False
    latency_ms: float = 0.0

    def snapshot(self, limits):
        return {
            **vars(self), "remaining_requests": max(0, limits.requests - self.attempts),
            "remaining_tokens": max(0, limits.tokens - self.charged_tokens),
            "spending_ceiling_nano_usd": limits.spend_nano_usd,
            "remaining_nano_usd": max(0, limits.spend_nano_usd - self.estimated_nano_usd),
            "reported_cost_nano_usd": None,
        }


class AIGateway:
    """Session-scoped accounting and single-flight execution over approved observations."""

    provider_id = "ai-gateway-v2"

    def __init__(self, registry, *, paid_authorized=False, transport=None):
        self._config = registry
        self._paid_authorized = boolean(paid_authorized)
        self._transport = transport if transport is not None else http_transport
        self._mock = transport is not None
        self._keys = {p.id: os.environ.get(p.api_key_env_var, "").strip() for p in registry.providers.values()}
        self._lock = threading.Lock()
        self._session = Usage()
        self._provider = {p: Usage() for p in registry.providers}
        self._available = {}
        self._evidence = {}
        self._subscription = {}
        self._inflight = {}
        self._completed = {}
        self._events = []
        self._fallback = OfflineRuleCouncilProvider()
        # Session authorization, credentials and availability must never be reused through a persisted cache.
        self.cache_binding = f"{self.provider_id}:{os.urandom(16).hex()}"

    @property
    def config(self):
        return self._config

    @property
    def paid_usage_authorized(self):
        return self._paid_authorized

    def register_development_observation(self, experiment_id, dataset_sha256, evidence):
        """Called by the trusted runtime with evidence extracted from a verified completed ledger run."""
        if (dataset_sha256 not in APPROVED_SYNTHETIC_FIXTURE_HASHES
                or evidence.get("partition") != "development"
                or evidence.get("approved_synthetic_observation") is not True):
            return
        if not re.fullmatch(r"[0-9a-f]{64}", experiment_id):
            raise ValueError("invalid experiment identity")
        item = ResearchInput(experiment_id, dataset_sha256,
                             integer(evidence["bars_count"]),
                             integer(evidence["structure_summary"]["total"]),
                             integer(evidence["fills_count"]), integer(evidence["orders_denied_count"]))
        with self._lock:
            previous = self._evidence.setdefault(experiment_id, item)
            if previous != item:
                raise ValueError("experiment evidence changed during this session")

    def _key(self, profile):
        secret = self._keys[profile.id]
        if not secret or len(secret) > 4096 or any(not 33 <= ord(c) <= 126 for c in secret):
            raise AttemptError("credential_unavailable")
        if any(secret == key for name, key in self._keys.items() if name != profile.id):
            raise AttemptError("credential_reused_across_providers")
        return secret

    def _exchange(self, profile, path, payload):
        secret = self._key(profile)
        raw = self._transport(profile, path, secret, payload)
        if len(raw) > profile.max_response_bytes:
            raise AttemptError("response_too_large")
        if any(key.encode() in raw for key in self._keys.values() if key and len(key) >= 4):
            raise AttemptError("credential_in_response")
        response = strict_json(raw)
        if not isinstance(response, dict):
            raise ValueError("expected response object")
        return response

    def discover_models(self):
        result = {}
        for p in self.config.providers.values():
            if not p.enabled or self.config.mode == "offline":
                result[p.id] = {"status": "disabled", "models": []}
                continue
            if p.models_path is None:
                result[p.id] = {"status": "manual-allowlist", "models": sorted(p.models)}
                continue
            try:
                data = self._exchange(p, p.models_path, None)["data"]
                if not isinstance(data, list):
                    raise ValueError("invalid model list")
                available = frozenset(identifier(m["id"]) for m in data) & p.models.keys()
                status = "verified-allowlist"
            except Exception:
                available, status = frozenset(), "discovery_failed"
            with self._lock:
                self._available[p.id] = available
                self._completed.clear()
            result[p.id] = {"status": status, "models": sorted(available)}
        return {"ok": all(v["status"] != "discovery_failed" for v in result.values()), "providers": result}

    def health_check(self):
        result = self.discover_models()
        return {**result, "reachable": result["ok"] and any(
            v["status"] == "verified-allowlist" for v in result["providers"].values())}

    def _reserve(self, p, model, capability, tokens):
        price = p.models[model]
        if not p.enabled or self.config.mode == "offline":
            raise AttemptError("external_inference_disabled")
        if capability not in p.capabilities:
            raise AttemptError("capability_unsupported")
        if p.models_path and model not in self._available.get(p.id, ()):
            raise AttemptError("model_availability_unverified")
        if price.tier == "unknown":
            raise AttemptError("unknown_pricing")
        if price.tier == "paid" and (self.config.mode != "budget-controlled" or not self.paid_usage_authorized):
            raise AttemptError("paid_usage_blocked")
        if price.tier == "subscription" and self.config.mode == "free-only":
            raise AttemptError("subscription_usage_blocked")
        subscription_key = (p.id, model)
        used = self._subscription.get(subscription_key, 0)
        if price.tier == "subscription" and used >= price.subscription_requests:
            raise AttemptError("subscription_exhausted")
        cost = price.estimate(tokens)
        budgets = ((self._session, self.config.limits), (self._provider[p.id], p.limits))
        for usage, limit in budgets:
            if (usage.overage or usage.attempts >= limit.requests
                    or usage.charged_tokens + tokens > limit.tokens
                    or usage.estimated_nano_usd + cost > limit.spend_nano_usd):
                raise AttemptError("budget_exhausted")
        for usage, _ in budgets:
            usage.attempts += 1
            usage.reserved_tokens += tokens
            usage.charged_tokens += tokens
            usage.estimated_nano_usd += cost
        if price.tier == "subscription":
            self._subscription[subscription_key] = used + 1

    def _execute(self, route, capability, role, evidence, fallback=False):
        profile = self.config.providers[route.provider]
        if capability not in profile.capabilities:
            raise AttemptError("capability_unsupported")
        adapter: Adapter = ADAPTERS[profile.protocol](profile)
        path, payload = adapter.request(capability, route, role, evidence)
        body = json.dumps(payload, separators=(",", ":"), ensure_ascii=True).encode()
        # Bound serialized input, including message framing and an additional protocol allowance.
        input_tokens = len(body) + 64
        if input_tokens > profile.max_context_tokens:
            raise AttemptError("context_limit_exceeded")
        tokens = input_tokens + (0 if capability == "embedding" else profile.max_output_tokens)
        self._key(profile)
        for attempt in range(profile.max_retries + 1):
            with self._lock:
                self._reserve(profile, route.model, capability, tokens)
            start = perf_counter()
            reported = None
            invalid_usage = False
            failure = None
            try:
                response = self._exchange(profile, path, body)
                try:
                    reported = adapter.usage_tokens(response)
                except (KeyError, TypeError, ValueError):
                    invalid_usage = True
                    raise
                value = adapter.decode(capability, route.model, response)
                if isinstance(value, str) and any(key and key in value for key in self._keys.values()):
                    raise AttemptError("credential_in_response")
            except AttemptError as exc:
                label = str(exc)
                failure = label if re.fullmatch(
                    r"http_[1-5][0-9]{2}|timeout|unreachable|redirect_blocked|authentication_failed|"
                    r"network_destination_blocked|response_too_large|credential_in_response", label
                ) else "transport_failed"
            except Exception:
                failure = "invalid_usage" if invalid_usage else "invalid_response"
            latency = round((perf_counter() - start) * 1000, 3)
            with self._lock:
                for usage in (self._session, self._provider[profile.id]):
                    usage.successful += failure is None
                    usage.failed += failure is not None
                    usage.latency_ms += latency
                    if reported is not None:
                        usage.reported_tokens += reported
                        if reported > tokens:
                            usage.charged_tokens += reported - tokens
                            unit_price = profile.models[route.model].max_nano_usd_per_token
                            usage.estimated_nano_usd += unit_price * (reported - tokens)
                    usage.overage |= invalid_usage or (reported is not None and reported > tokens)
                self._events.append({
                    "provider": profile.id, "requested_model": route.model,
                    "returned_model": response["model"] if failure is None else None,
                    "model_revision": (response["model"] if failure is None
                                       and profile.protocol == "opencode-go-system-one" else None), "capability": capability, "role": role,
                    "latency_ms": latency, "result": failure or "success",
                    "transport": "mock" if self._mock else profile.execution,
                    "retry": bool(attempt), "fallback": fallback,
                })
            if failure is None:
                return value, latency
            if failure not in TRANSIENT:
                break
        raise AttemptError(failure)

    def _approved_input(self, context):
        key = context.get("experiment_id")
        evidence = self._evidence.get(key) if isinstance(key, str) else None
        if (evidence is None or context.get("dataset") != evidence.dataset_sha256
                or context.get("synthetic_authorized") is not True
                or context.get("provenance_source") != "approved-synthetic-fixture"):
            raise AttemptError("private_evidence_blocked")
        return evidence

    def _council(self, role, context, evidence):
        routes = self.config.routes[role]
        tier = self.config.providers[routes[0].provider].models[routes[0].model].tier
        for index, route in enumerate(routes):
            if self.config.providers[route.provider].models[route.model].tier != tier:
                reason = "fallback_billing_tier_mismatch"
                break
            try:
                summary, latency = self._execute(route, "structured_output", role, evidence, bool(index))
                return {
                    "role": role, "provider": f"{route.provider}:{route.model}", "summary": summary,
                    "returned_model": route.model, "latency_ms": latency, "limits_mutable": False,
                    "prior_episode_count": len(context.get("prior_episodes", [])),
                    "execution_mode": "mock-ai" if self._mock else "external-ai",
                }
            except AttemptError as exc:
                reason = str(exc)
                if reason not in TRANSIENT:
                    break
        return self._offline(role, context, reason)

    def _offline(self, role, context, reason):
        with self._lock:
            self._events.append({"role": role, "result": reason, "transport": "deterministic-fallback"})
        return {**self._fallback.synthesize(role, context),
                "execution_mode": "deterministic-fallback", "fallback_reason": reason}

    def synthesize(self, role, context):
        if role not in self.config.routes:
            raise ValueError("unknown council role")
        if self.config.mode == "offline":
            return self._offline(role, context, "external_inference_disabled")
        try:
            evidence = self._approved_input(context)
        except AttemptError as exc:
            return self._offline(role, context, str(exc))
        key = (role, evidence)
        with self._lock:
            completed = self._completed.get(key)
            pending = self._inflight.get(key)
            if completed is not None:
                return {**completed, "execution_mode": "cached",
                        "prior_episode_count": len(context.get("prior_episodes", []))}
            if pending is None:
                self._inflight[key] = Future()
        if pending is not None:
            return {**pending.result(), "execution_mode": "cached"}
        future = self._inflight[key]
        try:
            result = self._council(role, context, evidence)
            if result["execution_mode"] in ("external-ai", "mock-ai"):
                with self._lock:
                    self._completed[key] = dict(result)
            future.set_result(dict(result))
            return result
        except BaseException as exc:
            future.set_exception(exc)
            raise
        finally:
            with self._lock:
                del self._inflight[key]

    def embed(self, provider_id: str, context: dict) -> EmbeddingResult:
        profile = self.config.providers[provider_id]
        return self._execute(Route(provider_id, profile.default_model), "embedding",
                             "SemanticMemory", self._approved_input(context))[0]

    def decide(self, provider_id: str, context: dict) -> DecisionResult:
        profile = self.config.providers[provider_id]
        return self._execute(Route(provider_id, profile.default_model), "decision",
                             "ResearchDecision", self._approved_input(context))[0]

    def usage_report(self):
        with self._lock:
            return {
                "session": self._session.snapshot(self.config.limits),
                "providers": {p: u.snapshot(self.config.providers[p].limits) for p, u in self._provider.items()},
                "subscription_attempts": {f"{p}/{m}": n for (p, m), n in self._subscription.items()},
                "events": [dict(event) for event in self._events],
                "availability": {p: sorted(models) for p, models in self._available.items()},
            }
