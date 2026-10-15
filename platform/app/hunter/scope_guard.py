"""Scope containment and in-process rate limiting for Hunter tool calls."""
from __future__ import annotations

import ipaddress
import threading
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from urllib.parse import urlsplit

DENY_PRIVATE_RANGES = True

_PRIVATE_NETWORKS = (
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("169.254.0.0/16"),
)


@dataclass(frozen=True)
class ScopeDecision:
    """The result of checking one URL against a scope policy."""

    allowed: bool
    reason: str


@dataclass
class ScopePolicy:
    """The explicit host, scheme, and request policy for one engagement."""

    allowed_hosts: set[str] = field(default_factory=set)
    allowed_schemes: set[str] = field(default_factory=lambda: {"https"})
    include_subdomains: bool = False
    rate_limit_rps: float = 1.0
    burst: int = 5
    allow_destructive: bool = False


def _normalise_host(host: str) -> str:
    value = host.strip().lower().rstrip(".")
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1]
    try:
        return ipaddress.ip_address(value).compressed
    except ValueError:
        return value


def _is_private_or_loopback(host: str) -> bool:
    """Return whether a literal host is one of the blocked local ranges."""
    if not DENY_PRIVATE_RANGES:
        return False
    if host == "localhost" or host.endswith(".localhost"):
        return True
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False

    if address.version == 4:
        return any(address in network for network in _PRIVATE_NETWORKS)
    if address == ipaddress.IPv6Address("::1"):
        return True
    mapped = address.ipv4_mapped
    return mapped is not None and any(mapped in network for network in _PRIVATE_NETWORKS)


def _decision(allowed: bool, reason: str) -> ScopeDecision:
    prefix = "SCOPE ALLOWED" if allowed else "SCOPE DENIED"
    return ScopeDecision(allowed=allowed, reason=f"{prefix}: {reason}")


class ScopeGuard:
    """Enforce URL scope and a token bucket for each requested host."""

    def __init__(self, policy: ScopePolicy):
        self.policy = policy
        self._allowed_hosts = {
            _normalise_host(host) for host in policy.allowed_hosts if host.strip()
        }
        self._allowed_schemes = {
            scheme.strip().lower() for scheme in policy.allowed_schemes if scheme.strip()
        }
        self._buckets: dict[str, tuple[float, float]] = {}
        self._lock = threading.Lock()

    def check(self, url: str) -> ScopeDecision:
        """Check scheme, local-address safety, and exact host scope."""
        try:
            parsed = urlsplit(url)
        except ValueError as exc:
            return _decision(False, f"invalid URL ({exc})")

        scheme = parsed.scheme.lower()
        if not scheme:
            return _decision(False, "URL has no scheme")
        if scheme in {"file", "data"}:
            return _decision(False, f"scheme {scheme!r} is never allowed")
        if scheme not in self._allowed_schemes:
            return _decision(False, f"scheme {scheme!r} is not allowed")

        try:
            _ = parsed.port
            host = _normalise_host(parsed.hostname or "")
        except ValueError as exc:
            return _decision(False, f"invalid URL host ({exc})")
        if not host:
            return _decision(False, "URL has no host")
        if _is_private_or_loopback(host):
            return _decision(False, f"private or loopback host {host!r}")
        if host in self._allowed_hosts:
            return _decision(True, f"exact host {host!r} is in scope")
        if self.policy.include_subdomains and any(
            host.endswith(f".{allowed_host}") for allowed_host in self._allowed_hosts
        ):
            return _decision(True, f"subdomain host {host!r} is in scope")
        return _decision(False, f"host {host!r} is off-target")

    def acquire(self, host: str) -> bool:
        """Consume one token for ``host`` without waiting for refill."""
        key = _normalise_host(host)
        capacity = max(0, int(self.policy.burst))
        refill_rate = max(0.0, float(self.policy.rate_limit_rps))
        now = time.monotonic()

        with self._lock:
            state = self._buckets.get(key)
            if state is None:
                tokens = float(capacity)
            else:
                tokens, last = state
                elapsed = max(0.0, now - last)
                tokens = min(float(capacity), tokens + elapsed * refill_rate)

            if tokens < 1.0:
                self._buckets[key] = (tokens, now)
                return False
            self._buckets[key] = (tokens - 1.0, now)
            return True

    def receipt(self, url: str, decision: ScopeDecision | bool) -> dict[str, object]:
        """Create an evidence-graph receipt for a scope decision."""
        if isinstance(decision, ScopeDecision):
            allowed = decision.allowed
            reason = decision.reason
        else:
            allowed = bool(decision)
            prefix = "SCOPE ALLOWED" if allowed else "SCOPE DENIED"
            reason = f"{prefix}: decision supplied without a reason"
        return {
            "url": url,
            "decision": allowed,
            "reason": reason,
            "timestamp": datetime.now(UTC).isoformat(),
        }
