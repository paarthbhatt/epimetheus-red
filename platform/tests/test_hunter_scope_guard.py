"""Unit tests for Hunter scope containment and per-host rate limiting."""
from __future__ import annotations

from datetime import datetime

import pytest

from app.hunter.scope_guard import ScopeGuard, ScopePolicy


@pytest.fixture
def guard() -> ScopeGuard:
    return ScopeGuard(
        ScopePolicy(
            allowed_hosts={"example.com"},
            include_subdomains=True,
        )
    )


def test_allows_exact_host_and_subdomains_when_enabled(guard: ScopeGuard):
    assert guard.check("https://example.com/path").allowed
    assert guard.check("https://api.example.com/path").allowed


def test_exact_host_policy_does_not_allow_subdomains():
    guard = ScopeGuard(ScopePolicy(allowed_hosts={"example.com"}))

    assert guard.check("https://example.com").allowed
    assert not guard.check("https://api.example.com").allowed


@pytest.mark.parametrize(
    "url",
    [
        "https://other.example.net",
        "https://localhost/admin",
        "https://127.0.0.1/admin",
        "https://127.42.0.1/admin",
        "https://10.0.0.1/admin",
        "https://172.16.0.1/admin",
        "https://172.31.255.254/admin",
        "https://192.168.1.1/admin",
        "https://169.254.1.1/admin",
        "https://[::1]/admin",
        "file:///etc/passwd",
        "data:text/plain,secret",
        "http://example.com/insecure",
    ],
)
def test_denies_off_target_private_and_unsafe_urls(guard: ScopeGuard, url: str):
    decision = guard.check(url)

    assert not decision.allowed
    assert "SCOPE DENIED" in decision.reason


def test_allows_explicitly_configured_scheme():
    guard = ScopeGuard(
        ScopePolicy(allowed_hosts={"example.com"}, allowed_schemes={"http", "https"})
    )

    assert guard.check("http://example.com").allowed


def test_rate_limiter_respects_burst_and_refills_without_sleep(monkeypatch):
    now = [100.0]
    monkeypatch.setattr("app.hunter.scope_guard.time.monotonic", lambda: now[0])
    guard = ScopeGuard(
        ScopePolicy(allowed_hosts={"example.com"}, rate_limit_rps=2.0, burst=3)
    )

    assert [guard.acquire("example.com") for _ in range(3)] == [True, True, True]
    assert guard.acquire("example.com") is False

    now[0] += 0.5
    assert guard.acquire("example.com") is True
    assert guard.acquire("example.com") is False

    now[0] += 1.0
    assert guard.acquire("example.com") is True


def test_rate_limiter_is_independent_per_host(monkeypatch):
    monkeypatch.setattr("app.hunter.scope_guard.time.monotonic", lambda: 10.0)
    guard = ScopeGuard(ScopePolicy(allowed_hosts=set(), burst=1))

    assert guard.acquire("one.example") is True
    assert guard.acquire("one.example") is False
    assert guard.acquire("two.example") is True


def test_receipts_carry_url_decision_reason_and_utc_timestamp(guard: ScopeGuard):
    url = "https://not-example.test"
    decision = guard.check(url)
    receipt = guard.receipt(url, decision)

    assert receipt["url"] == url
    assert receipt["decision"] is False
    assert receipt["reason"] == decision.reason
    parsed = datetime.fromisoformat(receipt["timestamp"])
    assert parsed.tzinfo is not None
    assert parsed.utcoffset().total_seconds() == 0


def test_denied_receipt_contains_scope_denied(guard: ScopeGuard):
    url = "https://off-target.test"
    receipt = guard.receipt(url, guard.check(url))

    assert "SCOPE DENIED" in receipt["reason"]
