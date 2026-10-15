"""Fixture-only tests for the passive Hunter adapters."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

from app.hunter.adapters import crtsh, js_analysis, wayback
from app.hunter.scope_guard import ScopePolicy
from app.schema.models import Severity


FIXTURES = Path(__file__).parent / "fixtures"


class FixtureResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def _policy(target_domain: str = "example.com") -> ScopePolicy:
    return ScopePolicy(allowed_hosts={target_domain}, include_subdomains=True)


def _fixture_json(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_crtsh_reads_fixture_and_applies_scope(monkeypatch):
    calls: list[str] = []
    payload = _fixture_json("crtsh_sample.json")

    async def fake_get(self, url, **kwargs):
        calls.append(url)
        return FixtureResponse(payload)

    monkeypatch.setattr(crtsh.httpx.AsyncClient, "get", fake_get)

    result = asyncio.run(crtsh.subdomains("example.com", _policy()))

    assert calls == ["https://crt.sh/?q=%.example.com&output=json"]
    assert result == ["api.example.com", "example.com", "www.example.com"]


def test_crtsh_rejects_a_domain_that_is_not_the_policy_target(monkeypatch):
    async def unexpected_get(self, url, **kwargs):
        raise AssertionError("out-of-policy domain must not reach crt.sh")

    monkeypatch.setattr(crtsh.httpx.AsyncClient, "get", unexpected_get)

    assert asyncio.run(crtsh.subdomains("other.example", _policy())) == []


def test_crtsh_network_errors_degrade_without_raising(monkeypatch):
    policy = _policy()

    async def failed_get(self, url, **kwargs):
        raise OSError("fixture transport failure")

    monkeypatch.setattr(crtsh.httpx.AsyncClient, "get", failed_get)

    assert asyncio.run(crtsh.subdomains("example.com", policy)) == []
    assert policy.degraded_reasons
    assert "crt.sh" in policy.degraded_reasons[0]


def test_wayback_returns_scoped_paths_with_interesting_paths_first(monkeypatch):
    calls: list[str] = []
    payload = _fixture_json("wayback_sample.json")

    async def fake_get(self, url, **kwargs):
        calls.append(url)
        return FixtureResponse(payload)

    monkeypatch.setattr(wayback.httpx.AsyncClient, "get", fake_get)

    result = asyncio.run(wayback.endpoints("example.com", _policy(), limit=5))

    assert calls == [
        "https://web.archive.org/cdx/search/cdx?url=*.example.com/*"
        "&output=json&collapse=urlkey&fl=original"
    ]
    assert result == [
        "/admin/users",
        "/api/v1/users",
        "/auth/login",
        "/debug/status",
        "/graphql",
    ]
    assert all(not path.startswith("http") for path in result)


def test_wayback_caps_results_and_excludes_off_scope_hosts(monkeypatch):
    payload = _fixture_json("wayback_sample.json")

    async def fake_get(self, url, **kwargs):
        return FixtureResponse(payload)

    monkeypatch.setattr(wayback.httpx.AsyncClient, "get", fake_get)

    result = asyncio.run(wayback.endpoints("example.com", _policy(), limit=2))

    assert result == ["/admin/users", "/api/v1/users"]
    assert "/admin/evil" not in result


def test_js_analysis_finds_fixture_classes_and_masks_secrets():
    js_text = (FIXTURES / "js_sample.js").read_text(encoding="utf-8")
    findings = js_analysis.analyze_js(js_text, "https://example.com/static/app.js")

    assert len(findings) >= 5
    assert any(f.severity in {Severity.CRITICAL, Severity.HIGH} for f in findings)
    assert any(f.severity is Severity.MEDIUM and "internal" in f.title.lower() for f in findings)
    assert any(f.severity is Severity.INFO and "source map" in f.title.lower() for f in findings)
    assert any(f.severity is Severity.MEDIUM and "outdated" in f.title.lower() for f in findings)

    evidence_text = json.dumps([f.model_dump(mode="json") for f in findings])
    assert "AKIAXTESTTESTTEST1234" not in evidence_text
    assert "ghp_TEST_ONLY_1234567890" not in evidence_text
    assert "TESTBEARER1234567890" not in evidence_text
    assert "AKIA...1234" in evidence_text
    assert "TEST...7890" in evidence_text
    assert all(f.evidence and f.evidence[0].payload["source_url"] == "https://example.com/static/app.js" for f in findings)


def test_js_analysis_is_pure_for_clean_javascript():
    assert js_analysis.analyze_js("const answer = 42;", "https://example.com/app.js") == []
