"""Supervisor-owned policy checks and durable reservations for Council calls."""

from contextlib import closing
from hashlib import sha256
import json
import os
import sqlite3

from azworxquant.v6.ai_gateway import (
    AttemptError, OpenAICompatibleAdapter, http_transport, integer, strict_json,
)
from azworxquant.v6.research_intelligence import external_profile_binding


class TerminalBroker:
    def __init__(self, config, secrets, *, paid_authorized=False, transport=None):
        self.registry = external_profile_binding(config, paid_authorized=paid_authorized)
        self.secrets = secrets
        self.paid_authorized = paid_authorized
        self.transport = http_transport if transport is None else transport
        self.routes = {
            (route.provider, route.model)
            for chain in self.registry.routes.values() for route in chain
        }
        self.mock = transport is not None or any(
            self.registry.providers[provider].execution == "local" for provider, _ in self.routes
        )
        self.subscription_caps = {}
        for profile in self.registry.providers.values():
            for price in profile.models.values():
                if price.tier == "subscription":
                    key = json.dumps(profile.origin)
                    self.subscription_caps[key] = min(
                        self.subscription_caps.get(key, price.subscription_requests),
                        price.subscription_requests,
                    )

    def __call__(self, provider_id, path, body, *, session_cfg, work, cycle):
        if session_cfg.get("mode") != "configured-external" or not session_cfg.get("external_authorized"):
            raise AttemptError("external_not_authorized")
        profile = self.registry.providers.get(provider_id)
        if not profile or not profile.enabled:
            raise AttemptError("provider_not_authorized")
        if path != profile.chat_path or "structured_output" not in profile.capabilities:
            raise AttemptError("capability_not_authorized")
        if profile.models_path:
            raise AttemptError("model_availability_unverified")
        try:
            payload = strict_json(body)
            if not isinstance(payload, dict):
                raise ValueError()
            required = {"model", "messages", "max_tokens"}
            if profile.json_response_format:
                required.add("response_format")
            if set(payload) != required or payload.get("response_format") != (
                {"type": "json_object"} if profile.json_response_format else None
            ):
                raise ValueError()
            model = payload["model"]
            if not isinstance(model, str):
                raise ValueError()
            output = integer(payload["max_tokens"], 1, profile.max_output_tokens)
            system, user = payload["messages"]
            for msg, role in ((system, "system"), (user, "user")):
                if set(msg) != {"role", "content"} or msg["role"] != role or not isinstance(msg["content"], str):
                    raise ValueError()
        except (ValueError, TypeError, KeyError):
            raise AttemptError("invalid_request_payload") from None
        if (provider_id, model) not in self.routes:
            raise AttemptError("model_not_authorized")
        price = profile.models[model]
        if price.tier == "paid" and not (
            self.registry.mode == "budget-controlled" and self.paid_authorized and session_cfg.get("paid_authorized")
        ):
            raise AttemptError("paid_usage_blocked")
        subscription = None
        if price.tier == "subscription":
            if self.registry.mode == "free-only":
                raise AttemptError("subscription_usage_blocked")
            if profile.is_go:
                # This broker does not fetch or attest current provider allowance.
                raise AttemptError("provider_allowance_unavailable")
            subscription = json.dumps(profile.origin)
        if price.tier == "unknown":
            raise AttemptError("unknown_pricing")

        legacy_usage = work / "broker_usage.json"
        if legacy_usage.exists() or legacy_usage.is_symlink():
            raise AttemptError("broker_legacy_usage")
        input_tokens = len(body) + 64
        if input_tokens > profile.max_context_tokens:
            raise AttemptError("context_limit_exceeded")
        tokens = input_tokens + output
        cost = price.estimate(tokens)
        secrets = {
            other.id: self.secrets.get(other.id) or os.environ.get(other.api_key_env_var, "")
            for other in self.registry.providers.values()
        }
        secret = secrets[provider_id]
        if not secret or len(secret) > 4096 or any(not 33 <= ord(char) <= 126 for char in secret):
            raise AttemptError("credential_unavailable")
        if any(secret == key and not profile.shares_credentials_with(self.registry.providers[other_id])
               for other_id, key in secrets.items() if other_id != provider_id):
            raise AttemptError("credential_reused_across_providers")

        # Canonical request identity survives supervisor and worker restart.
        fingerprint = sha256(json.dumps([cycle, provider_id, path, payload], sort_keys=True).encode()).hexdigest()
        database = work.parent / "jobs.sqlite"
        self.reserve(database, work.name, fingerprint, profile, session_cfg, tokens, cost, subscription)
        raw = self.transport(profile, path, secret, body)
        if len(raw) > profile.max_response_bytes:
            raise AttemptError("response_too_large")
        try:
            response = strict_json(raw)
        except (ValueError, TypeError):
            raise AttemptError("invalid_response") from None
        if not isinstance(response, dict):
            raise AttemptError("invalid_response")
        try:
            reported = OpenAICompatibleAdapter(profile).usage_tokens(response)
        except (ValueError, TypeError, KeyError):
            self.block_overage(database, work.name, fingerprint, tokens, cost)
            raise AttemptError("invalid_usage") from None
        if reported is not None and reported > tokens:
            self.block_overage(database, work.name, fingerprint, reported, price.estimate(reported))
            raise AttemptError("provider_usage_overage")
        if any(key.encode() in raw for key in secrets.values() if len(key) >= 4):
            raise AttemptError("credential_in_response")
        return raw

    def reserve(self, database, job_id, fingerprint, profile, cfg, tokens, cost, subscription):
        with closing(sqlite3.connect(database, timeout=3)) as db, db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS broker_reservations(
                job_id TEXT, fingerprint TEXT, provider TEXT, subscription TEXT,
                tokens INTEGER NOT NULL, cost INTEGER NOT NULL, overage INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (job_id, fingerprint))""")
            if db.execute("SELECT 1 FROM broker_reservations WHERE job_id=? AND fingerprint=?",
                          (job_id, fingerprint)).fetchone():
                raise AttemptError("broker_duplicate_request")
            if subscription and db.execute(
                "SELECT count(*) FROM broker_reservations WHERE subscription=?", (subscription,)
            ).fetchone()[0] >= self.subscription_caps[subscription]:
                raise AttemptError("subscription_exhausted")
            for provider, limits, request_cap in (
                (None, self.registry.limits, cfg["request_budget"]),
                (profile.id, profile.limits, cfg["provider_request_budget"]),
            ):
                requests, used_tokens, used_cost, overage = db.execute("""
                    SELECT count(*), coalesce(sum(tokens),0), coalesce(sum(cost),0), max(overage)
                    FROM broker_reservations WHERE job_id=? AND (? IS NULL OR provider=?)
                """, (job_id, provider, provider)).fetchone()
                if overage:
                    raise AttemptError("provider_usage_overage")
                if requests + 1 > min(request_cap, limits.requests):
                    raise AttemptError("provider_request_budget_exhausted" if provider else "request_budget_exhausted")
                if used_tokens + tokens > min(cfg["token_budget"], limits.tokens):
                    raise AttemptError("token_budget_exhausted")
                if used_cost + cost > min(cfg["cost_budget"], limits.spend_nano_usd):
                    raise AttemptError("cost_budget_exhausted")
            db.execute("""INSERT INTO broker_reservations(job_id,fingerprint,provider,subscription,tokens,cost)
                          VALUES (?,?,?,?,?,?)""",
                       (job_id, fingerprint, profile.id, subscription, tokens, cost))

    @staticmethod
    def block_overage(database, job_id, fingerprint, tokens, cost):
        with closing(sqlite3.connect(database, timeout=3)) as db, db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("UPDATE broker_reservations SET overage=1,tokens=?,cost=? WHERE job_id=? AND fingerprint=?",
                       (tokens, cost, job_id, fingerprint))
