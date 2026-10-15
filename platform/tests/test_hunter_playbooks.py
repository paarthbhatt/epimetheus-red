"""Fixture-only coverage for executable Hunter methodology playbooks."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.hunter import playbook_router
from app.hunter.playbooks.base import HTTPResponse
from app.schema.models import Engine, Evidence, Finding, FindingStatus, Severity


def _finding(fid: str = "dalfox-1") -> Finding:
    return Finding(
        finding_id=fid,
        engine=Engine.HUNTER,
        severity=Severity.MEDIUM,
        title="Fixture XSS candidate",
        description="fixture",
        evidence=[Evidence(evidence_id=f"{fid}-ev", kind="scan_output", engine=Engine.HUNTER)],
        status=FindingStatus.OPEN,
    )


def _context(body: str, *, headers=None, policy=None, surface=None, dalfox=None):
    def request(req):
        return HTTPResponse(status=200, headers=headers or {}, body=body, url=req["url"])

    return SimpleNamespace(
        target="https://target.example",
        policy=policy or {},
        surface=surface or {},
        receipts=[],
        phase_outputs={},
        http_request=request,
        dalfox=dalfox,
    )


@pytest.mark.parametrize(
    ("vector", "body", "policy", "surface", "headers", "expected"),
    [
        ("idor", "victim order account email", {"principals": [{"name": "attacker"}, {"name": "victim"}]}, {}, {}, "object-level"),
        ("auth", "reset accepted token still valid", {}, {}, {}, "reset"),
        ("logic", "accepted total price quantity", {}, {}, {}, "accepted"),
        ("graphql", "__schema types fields data user admin email", {"principals": [{"name": "attacker"}, {"name": "victim"}]}, {"endpoints": [{"route": "https://target.example/graphql"}]}, {}, "graphql"),
        ("ssrf", "fetched canary.example", {"ssrf_canary": "canary.example"}, {}, {}, "request forgery"),
        ("info", "SECRET=redacted stack trace openapi", {}, {}, {}, "disclosure"),
        ("cors", "profile email", {"principals": [{"name": "attacker", "headers": {"Cookie": "session=fixture"}}]}, {}, {"Access-Control-Allow-Origin": "https://evil.example", "Access-Control-Allow-Credentials": "true"}, "cors"),
    ],
)
def test_playbook_detection_has_receipt_anchor(vector, body, policy, surface, headers, expected):
    ctx = _context(body, policy=policy, surface=surface, headers=headers)

    findings = playbook_router.run(ctx, vector)

    assert findings
    assert any(expected in finding.title.lower() for finding in findings)
    receipt_ids = {receipt["receipt_id"] for receipt in ctx.receipts}
    for item in findings:
        assert item.context["receipts"]
        assert set(item.context["receipts"]).issubset(receipt_ids)


def test_xss_delegates_only_when_policy_allows():
    ctx = _context("", policy={"xss_probe": True}, dalfox=lambda target, policy: [_finding()])

    findings = playbook_router.run(ctx, "xss")

    assert len(findings) == 1
    assert findings[0].context["receipts"]
    assert any(receipt["status"] == "executed" for receipt in ctx.receipts)


@pytest.mark.parametrize("vector", ["idor", "ato", "logic", "graphql", "xss", "ssrf", "info", "cors"])
def test_playbook_skips_honestly_without_required_preconditions(vector: str):
    context = _context("victim account")
    context.target = ""
    assert playbook_router.run(context, vector) == []
    assert context.receipts
    assert any(str(receipt.get("status", "")).startswith("skipped") for receipt in context.receipts)


def test_router_rejects_multiple_and_unknown_vectors():
    context = _context("")
    with pytest.raises(ValueError, match="exactly one"):
        playbook_router.run(context, ["idor", "xss"])
    with pytest.raises(ValueError, match="unknown"):
        playbook_router.run(context, "not-a-playbook")
