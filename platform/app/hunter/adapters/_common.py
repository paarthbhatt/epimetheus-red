"""Small shared helpers for passive adapters."""
from __future__ import annotations

import importlib
from collections.abc import Mapping
from urllib.parse import urlsplit


def _value(policy, *names):
    if isinstance(policy, Mapping):
        for name in names:
            if name in policy:
                return policy[name]
    for name in names:
        value = getattr(policy, name, None)
        if value is not None:
            return value
    return None


def policy_target(policy) -> str | None:
    """Return the policy's target host, accepting the small policy variants in use."""
    value = _value(policy, "target_domain", "domain", "target_host", "host", "target")
    if isinstance(value, Mapping):
        value = _value(value, "domain", "host", "url")
    if not isinstance(value, str) or not value.strip():
        allowed_hosts = _value(policy, "allowed_hosts")
        if isinstance(allowed_hosts, (set, list, tuple)) and len(allowed_hosts) == 1:
            value = next(iter(allowed_hosts))
        else:
            return None
    candidate = value.strip().lower().rstrip(".")
    if "://" in candidate:
        candidate = urlsplit(candidate).hostname or ""
    return candidate.lstrip("*.") or None


def normalise_host(value: str) -> str:
    candidate = value.strip().lower().rstrip(".")
    if "://" in candidate:
        candidate = urlsplit(candidate).hostname or ""
    else:
        candidate = urlsplit(f"//{candidate}").hostname or candidate
    return candidate.rstrip(".")


def host_in_scope(host: str, policy, scheme: str = "https") -> bool:
    """Use the platform guard when present, then apply a safe target-host fallback."""
    host = normalise_host(host)
    if not host:
        return False

    for method_name in ("allows_host", "is_in_scope", "host_in_scope"):
        method = getattr(policy, method_name, None)
        if callable(method):
            try:
                return bool(method(host))
            except (TypeError, ValueError):
                pass

    try:
        scope_guard = importlib.import_module("app.hunter.scope_guard")
    except ImportError:
        scope_guard = None
    if scope_guard is not None:
        for function_name in ("is_in_scope", "host_in_scope"):
            function = getattr(scope_guard, function_name, None)
            if callable(function):
                try:
                    return bool(function(host, policy))
                except (TypeError, ValueError):
                    pass
        guard_class = getattr(scope_guard, "ScopeGuard", None)
        if guard_class is not None:
            try:
                decision = guard_class(policy).check(f"{scheme}://{host}/")
            except (AttributeError, TypeError, ValueError):
                pass
            else:
                allowed = getattr(decision, "allowed", None)
                if allowed is not None:
                    return bool(allowed)

    target = policy_target(policy)
    allowed = _value(policy, "allowed_hosts", "allowed_domains", "included_hosts", "inclusions")
    if isinstance(allowed, str):
        allowed = [allowed]
    if allowed:
        include_subdomains = bool(_value(policy, "include_subdomains"))
        return any(
            host == normalise_host(str(item))
            or (include_subdomains and host.endswith(f".{normalise_host(str(item))}"))
            for item in allowed
        )
    if target is None:
        return False
    return host == target or host.endswith(f".{target}")
    return False


def record_degraded(policy, reason: str) -> None:
    """Record degradation when the policy exposes a receipt/reason sink."""
    recorder = getattr(policy, "record_degraded", None)
    if callable(recorder):
        try:
            recorder(reason)
        except Exception:
            pass
        return
    reasons = getattr(policy, "degraded_reasons", None)
    if isinstance(reasons, list):
        reasons.append(reason)
        return
    if isinstance(policy, Mapping):
        try:
            policy.setdefault("degraded_reasons", []).append(reason)
        except (AttributeError, TypeError):
            pass
        return
    try:
        setattr(policy, "degraded_reasons", [reason])
    except (AttributeError, TypeError):
        pass
