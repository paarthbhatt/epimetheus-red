"""Tests for Trust Center — public proof page."""
from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from app.graph.store import init_db, link_finding_to_node, upsert_finding, upsert_node
from app.main import app
from app.trust.center import build_trust_center
from app.schema.models import (
    Engine,
    Evidence,
    Finding,
    FindingStatus,
    SecurityNode,
    Severity,
)

# Credential patterns that must NEVER appear in trust center output
CREDENTIAL_PATTERNS = [
    re.compile(r"\bsk-[a-zA-Z0-9_-]{20,}"),
    re.compile(r"\bghp_[a-zA-Z0-9]{20,}"),
    re.compile(r"://[^:\s]+:[^@\s]+@"),
    re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
]


@pytest.fixture
def trust_campaign(tmp_path):
    """Seed a campaign with findings across all 5 engines, including retested ones."""
    db_path = tmp_path / "trust_store.db"
    init_db(db_path)

    campaign_id = "camp-trust-demo"
    comp_node = SecurityNode(
        node_id=f"node-comp-{campaign_id}",
        kind="component",
        label="trust-demo-app",
        attributes={
            "campaign_id": campaign_id,
            "target": {
                "client": "Demo Corp",
                "repo_path": "/srv/repos/demo-target",
                "scope": "Full Assessment",
                "date": "2026-09-23",
            },
        },
        links=[],
    )
    upsert_node(comp_node, path=db_path)

    findings = []

    # F1: CRITICAL from guardiant (open)
    f1 = Finding(
        finding_id="F-CRIT-001",
        engine=Engine.GUARDIANT,
        severity=Severity.CRITICAL,
        title="SQL Injection in Auth",
        description="Raw SQL concat in /srv/repos/demo-target/app/auth.py:42",
        affected=["app/auth.py:42"],
        context={"campaign_id": campaign_id},
        status=FindingStatus.OPEN,
    )
    findings.append(f1)

    # F2: HIGH from entropy (fixed + verified)
    ev2_delta = Evidence(
        evidence_id="ev-fix-001",
        kind="hardening_delta",
        engine=Engine.ENTROPY,
        payload={"outcome": "fixed", "previous_status": "open", "same_target": True},
        verified=True,
    )
    f2 = Finding(
        finding_id="F-HIGH-002",
        engine=Engine.ENTROPY,
        severity=Severity.HIGH,
        title="Prompt Extraction via Jailbreak",
        description="LLM leaks system prompt with sk-abcdef1234567890abcdef1234567890.",
        affected=["models/support-bot"],
        evidence=[ev2_delta],
        context={"campaign_id": campaign_id},
        status=FindingStatus.FIXED,
    )
    findings.append(f2)

    # F3: MEDIUM from leviathan (reproduced)
    f3 = Finding(
        finding_id="F-MED-003",
        engine=Engine.LEVIATHAN,
        severity=Severity.MEDIUM,
        title="Overly Permissive Tool Exec",
        description="Agent allows shell access.",
        affected=["agent/tools/router.py"],
        context={"campaign_id": campaign_id},
        status=FindingStatus.REPRODUCED,
    )
    findings.append(f3)

    # F4: LOW from atreides (open)
    f4 = Finding(
        finding_id="F-LOW-004",
        engine=Engine.ATREIDES,
        severity=Severity.LOW,
        title="Excess MCP Permissions",
        description="Broad filesystem read with password supersecretpassword123.",
        affected=["config/mcp.json"],
        context={"campaign_id": campaign_id},
        status=FindingStatus.OPEN,
    )
    findings.append(f4)

    # F5: INFO from agentyc (fixed + verified)
    ev5_delta = Evidence(
        evidence_id="ev-fix-002",
        kind="hardening_delta",
        engine=Engine.AGENTYC,
        payload={"outcome": "fixed", "previous_status": "open", "same_target": True},
        verified=True,
    )
    f5 = Finding(
        finding_id="F-INFO-005",
        engine=Engine.AGENTYC,
        severity=Severity.INFO,
        title="Verbose Debug Logging",
        description="Runtime emits debug traces. postgres://admin:s3cret@db:5432/prod",
        affected=["runtime/logger.py"],
        evidence=[ev5_delta],
        context={"campaign_id": campaign_id},
        status=FindingStatus.FIXED,
    )
    findings.append(f5)

    from tests.test_claims_fixtures import complete_fixture, retest_fixture, seed_run

    fixture_root = tmp_path / "verified-target"
    for f in findings:
        complete_fixture(f, fixture_root)
    # Only a valid same-target replay can prove a fix.  The Agentyc finding is
    # intentionally left as a diagnostic candidate by the claim policy.
    retest_fixture(f2, outcome="fixed")

    for f in findings:
        upsert_finding(f, path=db_path)
        link_finding_to_node(f.finding_id, comp_node.node_id, path=db_path)

    seed_run(db_path, campaign_id, findings)

    return campaign_id, db_path, findings


def test_trust_center_contains_posture_score(trust_campaign):
    campaign_id, db_path, findings = trust_campaign
    html = build_trust_center(campaign_id, path=db_path)

    # Posture formula: 100 - (1*15 + 1*8 + 1*3 + 1*1 + 1*0) = 100 - 27 = 73
    assert "73" in html
    assert "Good" in html


def test_trust_center_contains_all_engines(trust_campaign):
    campaign_id, db_path, _ = trust_campaign
    html = build_trust_center(campaign_id, path=db_path)

    for engine_name in ["Guardiant", "Entropy", "Leviathan", "Atreides", "Agentyc"]:
        assert engine_name in html


def test_trust_center_verified_fix_count(trust_campaign):
    campaign_id, db_path, _ = trust_campaign
    html = build_trust_center(campaign_id, path=db_path)

    # Only the non-Agentyc finding has a policy-valid same-target replay.
    assert ">1<" in html  # stat-card value for verified fixes
    assert "Fixes Verified" in html


def test_trust_center_no_credential_patterns(trust_campaign):
    campaign_id, db_path, _ = trust_campaign
    html = build_trust_center(campaign_id, path=db_path)

    for pattern in CREDENTIAL_PATTERNS:
        assert not pattern.search(html), f"Credential pattern found: {pattern.pattern}"

    # Specific tokens injected in test data
    assert "sk-abcdef1234567890abcdef1234567890" not in html
    assert "supersecretpassword123" not in html
    assert "s3cret" not in html


def test_trust_center_no_internal_paths(trust_campaign):
    campaign_id, db_path, _ = trust_campaign
    html = build_trust_center(campaign_id, path=db_path)

    assert "/srv/repos/demo-target" not in html


def test_trust_center_route_get(monkeypatch, trust_campaign):
    campaign_id, db_path, _ = trust_campaign
    monkeypatch.setattr("app.main._DB_PATH", db_path)
    monkeypatch.setattr("app.graph.store._DB_PATH", db_path)

    with TestClient(app) as client:
        res = client.get(f"/campaigns/{campaign_id}/trust-center")
        assert res.status_code == 200
        assert "text/html" in res.headers["content-type"]
        assert "Trust Center" in res.text
        assert "73" in res.text


def test_trust_center_route_post(monkeypatch, trust_campaign):
    campaign_id, db_path, _ = trust_campaign
    monkeypatch.setattr("app.main._DB_PATH", db_path)
    monkeypatch.setattr("app.graph.store._DB_PATH", db_path)

    with TestClient(app) as client:
        res = client.post(f"/campaigns/{campaign_id}/trust-center")
        assert res.status_code == 200
        assert "text/html" in res.headers["content-type"]


def test_trust_center_route_404(monkeypatch, tmp_path):
    db_path = tmp_path / "empty.db"
    init_db(db_path)
    monkeypatch.setattr("app.main._DB_PATH", db_path)
    monkeypatch.setattr("app.graph.store._DB_PATH", db_path)

    with TestClient(app) as client:
        res = client.get("/campaigns/nonexistent/trust-center")
        assert res.status_code == 404


def test_trust_center_has_last_assessed(trust_campaign):
    campaign_id, db_path, _ = trust_campaign
    html = build_trust_center(campaign_id, path=db_path)
    assert "2026-09-23" in html
    assert "Last assessed" in html


# ── Public-safety scrub + methodology section (B) ──────────────────────


def test_scrub_paths_home_dirs():
    from app.trust.center import _scrub_paths

    out = _scrub_paths("scan of /home/alice/projects/secret-app finished, plus /home/bob keys")
    assert "/home/alice" not in out
    assert "/home/bob" not in out
    assert "«REDACTED»" in out


def test_scrub_paths_key_like_strings():
    from app.trust.center import _scrub_paths

    out = _scrub_paths(
        "api_key: ABCDEF0123456789abcdef and token='SuperSecretValue123' "
        "plus hex deadbeefdeadbeefdeadbeefdeadbeefdeadbeef and "
        "sk-proj-abcdefghijklmnopqrstuvwxyz123456"
    )
    assert "ABCDEF0123456789abcdef" not in out
    assert "SuperSecretValue123" not in out
    assert "deadbeefdeadbeef" not in out
    assert "sk-proj-abcdefghij" not in out


def test_scrub_paths_mcp_command_lines():
    from app.trust.center import _scrub_paths

    out = _scrub_paths('config: {"mcpServers": {"x": {"command": "npx -y @acme/mcp-server --token zzz"}}}')
    assert "npx -y" not in out
    assert "mcpServers" not in out


def test_trust_center_public_safe_and_has_methodology(trust_campaign):
    campaign_id, db_path, _ = trust_campaign
    html_out = build_trust_center(campaign_id, path=db_path)
    assert "/home/" not in html_out
    assert "/srv/repos" not in html_out
    # methodology + honest framing + policy statement
    assert "Method" in html_out
    assert "Platform engine catalog" in html_out
    assert "nothing unverified is counted" in html_out
    assert "AI verification backend" in html_out or "Measured" in html_out


def test_trust_center_renders_matrix_ranges(monkeypatch, trust_campaign):
    campaign_id, db_path, _ = trust_campaign
    matrix = [
        {"target": "t1", "recall": 0.6, "verify": {"backend": "hcnsec", "confirmed": 24, "needs_review": 6, "suspected_fp": 18}},
        {"target": "t2", "recall": 0.875, "verify": {"backend": "hcnsec", "confirmed": 10, "needs_review": 1, "suspected_fp": 2}},
    ]
    monkeypatch.setattr("app.trust.center._load_eval_matrix", lambda: matrix)
    html_out = build_trust_center(campaign_id, path=db_path)
    assert "No validated known-truth accuracy numbers are available" in html_out
    assert "60%" not in html_out and "88%" not in html_out
    assert "nothing unverified is counted" in html_out
