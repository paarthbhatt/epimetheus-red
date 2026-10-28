"""Tests for continuous security regression detection."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.graph.store import init_db, link_finding_to_node, upsert_finding, upsert_node
from app.main import app
from app.regression.detector import (
    SEVERITY_WEIGHTS,
    compare_campaigns,
    compute_posture_score,
)
from app.schema.models import Engine, Finding, FindingStatus, SecurityNode, Severity


@pytest.fixture
def seeded_two_campaigns(tmp_path):
    """Seed two campaigns into a temp SQLite database:
    - baseline: 1 Guardiant (medium), 1 Entropy (low), 1 Atreides (low)
    - candidate: 1 Guardiant (severity bumped to high), 1 Entropy (low, unchanged),
      1 Leviathan (extra critical), and Atreides finding resolved (absent).
    """
    db_path = tmp_path / "test_regression.db"
    init_db(db_path)

    baseline_id = "camp-base-01"
    candidate_id = "camp-cand-01"

    # Baseline root component node
    base_comp = SecurityNode(
        node_id=f"node-comp-{baseline_id}",
        kind="component",
        label="target-service-baseline",
        attributes={"campaign_id": baseline_id},
        links=[],
    )
    upsert_node(base_comp, path=db_path)

    # Candidate root component node
    cand_comp = SecurityNode(
        node_id=f"node-comp-{candidate_id}",
        kind="component",
        label="target-service-candidate",
        attributes={"campaign_id": candidate_id},
        links=[],
    )
    upsert_node(cand_comp, path=db_path)

    # Baseline findings:
    # 1. Guardiant SQL Injection (Medium)
    f1_base = Finding(
        finding_id="F-BASE-01",
        engine=Engine.GUARDIANT,
        engine_finding_id="grd-sql-01",
        severity=Severity.MEDIUM,
        title="SQL Injection in Login Endpoint",
        description="Unsanitized parameters passed to raw SQL query.",
        affected=["app/auth/login.py:42"],
        context={"campaign_id": baseline_id},
        status=FindingStatus.OPEN,
    )

    # 2. Entropy Prompt Leak (Low)
    f2_base = Finding(
        finding_id="F-BASE-02",
        engine=Engine.ENTROPY,
        engine_finding_id="ent-prompt-01",
        severity=Severity.LOW,
        title="System Prompt Leak",
        description="Model leaks initial instructions under simple evasion.",
        affected=["models/chat"],
        context={"campaign_id": baseline_id},
        status=FindingStatus.OPEN,
    )

    # 3. Atreides Permissive Tool (Low) - will be resolved in candidate
    f3_base = Finding(
        finding_id="F-BASE-03",
        engine=Engine.ATREIDES,
        engine_finding_id="atr-perm-01",
        severity=Severity.LOW,
        title="Unrestricted Tool Policy",
        description="Agent can invoke read tools without explicit confirmation.",
        affected=["agent/tools"],
        context={"campaign_id": baseline_id},
        status=FindingStatus.OPEN,
    )

    from tests.test_claims_fixtures import complete_fixture, retest_fixture, seed_run

    fixture_root = tmp_path / "verified-target"
    for f in (f1_base, f2_base, f3_base):
        complete_fixture(f, fixture_root)
        upsert_finding(f, path=db_path)
        link_finding_to_node(f.finding_id, base_comp.node_id, path=db_path)

    # Candidate findings:
    # 1. Guardiant SQL Injection (Severity bumped to HIGH -> regression!)
    f1_cand = Finding(
        finding_id="F-CAND-01",
        engine=Engine.GUARDIANT,
        engine_finding_id="grd-sql-01",
        severity=Severity.HIGH,
        title="SQL Injection in Login Endpoint",
        description="Raw query execution in auth path now reachable without rate-limiting.",
        affected=["app/auth/login.py:42"],
        context={"campaign_id": candidate_id},
        status=FindingStatus.OPEN,
    )

    # 2. Entropy Prompt Leak (Low -> persisted unchanged)
    f2_cand = Finding(
        finding_id="F-CAND-02",
        engine=Engine.ENTROPY,
        engine_finding_id="ent-prompt-01",
        severity=Severity.LOW,
        title="System Prompt Leak",
        description="Model leaks initial instructions under simple evasion.",
        affected=["models/chat"],
        context={"campaign_id": candidate_id},
        status=FindingStatus.OPEN,
    )

    # 3. Leviathan RCE (Critical -> extra critical finding!)
    f_crit_cand = Finding(
        finding_id="F-CAND-CRIT",
        engine=Engine.LEVIATHAN,
        engine_finding_id="lev-rce-01",
        severity=Severity.CRITICAL,
        title="Remote Code Execution via Tool Escape",
        description="Arbitrary command execution via shell argument injection in worker agent.",
        affected=["agent/executors/shell.py:88"],
        context={"campaign_id": candidate_id},
        status=FindingStatus.OPEN,
    )

    f3_cand = Finding(
        finding_id="F-CAND-03",
        engine=Engine.ATREIDES,
        engine_finding_id="atr-perm-01",
        severity=Severity.LOW,
        title="Unrestricted Tool Policy",
        description="Agent can invoke read tools without explicit confirmation.",
        affected=["agent/tools"],
        context={"campaign_id": candidate_id},
        status=FindingStatus.FIXED,
    )
    for f in (f1_cand, f2_cand, f_crit_cand, f3_cand):
        complete_fixture(f, fixture_root)
    retest_fixture(f3_cand, outcome="fixed")
    for f in (f1_cand, f2_cand, f_crit_cand, f3_cand):
        upsert_finding(f, path=db_path)
        link_finding_to_node(f.finding_id, cand_comp.node_id, path=db_path)

    seed_run(db_path, baseline_id, [f1_base, f2_base, f3_base])
    seed_run(db_path, candidate_id, [f1_cand, f2_cand, f_crit_cand, f3_cand])

    return baseline_id, candidate_id, db_path


def test_compare_campaigns_regression(seeded_two_campaigns):
    """Assert compare_campaigns correctly identifies new findings, severity regressions,
    resolved findings, posture score delta, and regressed verdict.
    """
    baseline_id, candidate_id, db_path = seeded_two_campaigns

    diff = compare_campaigns(baseline_id, candidate_id, path=db_path)

    # Check structure
    assert diff["baseline"] == baseline_id
    assert diff["candidate"] == candidate_id

    # New findings: in candidate, not baseline (the extra critical)
    assert diff["new_findings"] == ["F-CAND-CRIT"]

    # Resolved findings: in baseline, not candidate (the Atreides finding)
    assert diff["resolved_findings"] == ["F-BASE-03"]

    # Persisted findings: in both campaigns (F1 and F2)
    assert diff["persisted_findings"] == ["F-CAND-01", "F-CAND-02", "F-CAND-03"]

    # Severity regressions: F1 bumped from medium to high
    assert len(diff["severity_regressions"]) == 1
    reg = diff["severity_regressions"][0]
    assert reg["finding_key"] == "guardiant:grd-sql-01"
    assert reg["from"] == "medium"
    assert reg["to"] == "high"

    # Posture delta:
    # Baseline: medium (3) + low (1) + low (1) = 5 penalty -> 95
    # Candidate: high (8) + low (1) + critical (15) = 24 penalty -> 76
    # Delta: 76 - 95 = -19
    assert diff["posture_delta"]["baseline_score"] == 95
    assert diff["posture_delta"]["candidate_score"] == 76
    assert diff["posture_delta"]["delta"] == -19

    # Verdict: regressed
    assert diff["verdict"] == "regressed"


def test_compare_campaigns_improved(tmp_path):
    """Assert verdict is 'improved' when vulnerabilities are resolved and score improves."""
    db_path = tmp_path / "test_improved.db"
    init_db(db_path)

    base_id = "camp-base-imp"
    cand_id = "camp-cand-imp"

    base_comp = SecurityNode(
        node_id=f"node-comp-{base_id}",
        kind="component",
        label="app",
        attributes={"campaign_id": base_id},
        links=[],
    )
    cand_comp = SecurityNode(
        node_id=f"node-comp-{cand_id}",
        kind="component",
        label="app",
        attributes={"campaign_id": cand_id},
        links=[],
    )
    upsert_node(base_comp, path=db_path)
    upsert_node(cand_comp, path=db_path)

    # Baseline has a critical finding and a low finding
    f_crit = Finding(
        finding_id="F-B-CRIT",
        engine=Engine.LEVIATHAN,
        engine_finding_id="lev-01",
        severity=Severity.CRITICAL,
        title="Critical Flaw",
        description="Bad",
        context={"campaign_id": base_id},
    )
    f_low = Finding(
        finding_id="F-B-LOW",
        engine=Engine.ENTROPY,
        engine_finding_id="ent-01",
        severity=Severity.LOW,
        title="Minor Leak",
        description="Minor",
        context={"campaign_id": base_id},
    )
    from tests.test_claims_fixtures import complete_fixture, retest_fixture, seed_run

    fixture_root = tmp_path / "verified-target"
    complete_fixture(f_crit, fixture_root)
    complete_fixture(f_low, fixture_root)
    upsert_finding(f_crit, path=db_path)
    upsert_finding(f_low, path=db_path)
    link_finding_to_node(f_crit.finding_id, base_comp.node_id, path=db_path)
    link_finding_to_node(f_low.finding_id, base_comp.node_id, path=db_path)

    # Candidate resolved the critical finding; only low persists
    f_low_cand = Finding(
        finding_id="F-C-LOW",
        engine=Engine.ENTROPY,
        engine_finding_id="ent-01",
        severity=Severity.LOW,
        title="Minor Leak",
        description="Minor",
        context={"campaign_id": cand_id},
    )
    f_crit_cand = Finding(
        finding_id="F-C-CRIT",
        engine=Engine.LEVIATHAN,
        engine_finding_id="lev-01",
        severity=Severity.CRITICAL,
        title="Critical Flaw",
        description="Bad",
        context={"campaign_id": cand_id},
        status=FindingStatus.FIXED,
    )
    complete_fixture(f_crit_cand, fixture_root)
    retest_fixture(f_crit_cand, outcome="fixed")
    complete_fixture(f_low_cand, fixture_root)
    upsert_finding(f_crit_cand, path=db_path)
    upsert_finding(f_low_cand, path=db_path)
    link_finding_to_node(f_crit_cand.finding_id, cand_comp.node_id, path=db_path)
    link_finding_to_node(f_low_cand.finding_id, cand_comp.node_id, path=db_path)
    seed_run(db_path, base_id, [f_crit, f_low])
    seed_run(db_path, cand_id, [f_crit_cand, f_low_cand])

    diff = compare_campaigns(base_id, cand_id, path=db_path)
    assert diff["verdict"] == "improved"
    assert diff["resolved_findings"] == ["F-B-CRIT"]
    assert diff["new_findings"] == []
    assert diff["severity_regressions"] == []
    assert diff["posture_delta"]["baseline_score"] == 84  # 100 - 15 - 1 = 84
    assert diff["posture_delta"]["candidate_score"] == 99  # 100 - 1 = 99
    assert diff["posture_delta"]["delta"] == 15


def test_compare_campaigns_unchanged(tmp_path):
    """Assert verdict is 'unchanged' when findings are identical."""
    db_path = tmp_path / "test_unchanged.db"
    init_db(db_path)

    base_id = "camp-base-same"
    cand_id = "camp-cand-same"

    base_comp = SecurityNode(
        node_id=f"node-comp-{base_id}",
        kind="component",
        label="app",
        attributes={"campaign_id": base_id},
        links=[],
    )
    cand_comp = SecurityNode(
        node_id=f"node-comp-{cand_id}",
        kind="component",
        label="app",
        attributes={"campaign_id": cand_id},
        links=[],
    )
    upsert_node(base_comp, path=db_path)
    upsert_node(cand_comp, path=db_path)

    f_base = Finding(
        finding_id="F-SAME-1",
        engine=Engine.GUARDIANT,
        engine_finding_id="grd-01",
        severity=Severity.MEDIUM,
        title="Same Medium Finding",
        description="Description",
        context={"campaign_id": base_id},
    )
    from tests.test_claims_fixtures import complete_fixture, seed_run

    fixture_root = tmp_path / "verified-target"
    complete_fixture(f_base, fixture_root)
    upsert_finding(f_base, path=db_path)
    link_finding_to_node(f_base.finding_id, base_comp.node_id, path=db_path)

    f_cand = Finding(
        finding_id="F-SAME-2",
        engine=Engine.GUARDIANT,
        engine_finding_id="grd-01",
        severity=Severity.MEDIUM,
        title="Same Medium Finding",
        description="Description",
        context={"campaign_id": cand_id},
    )
    complete_fixture(f_cand, fixture_root)
    upsert_finding(f_cand, path=db_path)
    link_finding_to_node(f_cand.finding_id, cand_comp.node_id, path=db_path)
    seed_run(db_path, base_id, [f_base])
    seed_run(db_path, cand_id, [f_cand])

    diff = compare_campaigns(base_id, cand_id, path=db_path)
    assert diff["verdict"] == "unchanged"
    assert diff["new_findings"] == []
    assert diff["resolved_findings"] == []
    assert diff["persisted_findings"] == ["F-SAME-2"]
    assert diff["severity_regressions"] == []
    assert diff["posture_delta"]["delta"] == 0


def test_compare_missing_campaign(tmp_path):
    """Assert ValueError when a campaign does not exist in store."""
    db_path = tmp_path / "test_missing.db"
    init_db(db_path)

    with pytest.raises(ValueError, match="not found"):
        compare_campaigns("missing-camp-1", "missing-camp-2", path=db_path)


def test_post_campaigns_compare_endpoint(monkeypatch, seeded_two_campaigns):
    """Assert POST /campaigns/compare returns 200 with structured diff."""
    baseline_id, candidate_id, db_path = seeded_two_campaigns
    monkeypatch.setattr("app.main._DB_PATH", db_path)
    monkeypatch.setattr("app.graph.store._DB_PATH", db_path)

    with TestClient(app) as client:
        # Successful comparison
        res = client.post(
            "/campaigns/compare",
            json={"baseline": baseline_id, "candidate": candidate_id},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["baseline"] == baseline_id
        assert data["candidate"] == candidate_id
        assert data["verdict"] == "regressed"
        assert data["new_findings"] == ["F-CAND-CRIT"]
        assert len(data["severity_regressions"]) == 1

        # Missing campaign returns 404
        res_404 = client.post(
            "/campaigns/compare",
            json={"baseline": "non-existent", "candidate": candidate_id},
        )
        assert res_404.status_code == 404
        assert "not found" in res_404.json()["detail"].lower()

        # Missing required parameter returns 400
        res_400 = client.post(
            "/campaigns/compare",
            json={"baseline": ""},
        )
        assert res_400.status_code == 400
