"""Tests for POST /campaigns/compare and campaign listing routes."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.graph.store import init_db, upsert_finding, upsert_node
from app.main import app
from app.schema.models import Engine, Finding, FindingStatus, SecurityNode, Severity


@pytest.fixture
def seeded_compare_db(tmp_path):
    """Seed two campaigns in SQLite store for API comparison testing."""
    db_path = tmp_path / "compare_api_test.db"
    init_db(db_path)

    base_id = "camp-base-api"
    cand_id = "camp-cand-api"

    # Base component node
    base_comp = SecurityNode(
        node_id=f"node-comp-{base_id}",
        kind="component",
        label="demo-service",
        attributes={"campaign_id": base_id, "target": {"repo_path": "/srv/demo"}},
        links=[],
    )
    upsert_node(base_comp, path=db_path)

    # Cand component node
    cand_comp = SecurityNode(
        node_id=f"node-comp-{cand_id}",
        kind="component",
        label="demo-service-hardened",
        attributes={"campaign_id": cand_id, "target": {"repo_path": "/srv/demo-hardened"}},
        links=[],
    )
    upsert_node(cand_comp, path=db_path)

    # Base finding (Medium)
    f_base = Finding(
        finding_id="F-BASE-001",
        engine=Engine.GUARDIANT,
        engine_finding_id="grd-sql-001",
        severity=Severity.MEDIUM,
        title="SQL Injection",
        description="SQL injection in query",
        affected=["app.py:10"],
        context={"campaign_id": base_id},
        status=FindingStatus.OPEN,
    )
    from tests.test_claims_fixtures import complete_fixture, seed_run

    complete_fixture(f_base, tmp_path / "base-target")
    upsert_finding(f_base, path=db_path)
    seed_run(db_path, base_id, [f_base])
    seed_run(db_path, cand_id, [])

    # Cand finding: same key, resolved (absent in cand)
    # Cand has no findings (or fixed)
    return db_path, base_id, cand_id


def test_get_campaigns_route(seeded_compare_db, monkeypatch):
    """Test GET /campaigns returns distinct campaigns."""
    db_path, base_id, cand_id = seeded_compare_db
    monkeypatch.setattr("app.main._DB_PATH", db_path)
    monkeypatch.setattr("app.graph.store._DB_PATH", db_path)

    with TestClient(app) as client:
        res = client.get("/campaigns")
        assert res.status_code == 200
        campaigns = res.json()
        assert isinstance(campaigns, list)
        cids = [c["campaign_id"] for c in campaigns]
        assert base_id in cids
        assert cand_id in cids


def test_compare_route_missing_args(seeded_compare_db, monkeypatch):
    """Test POST /campaigns/compare returns 400 when IDs are missing."""
    db_path, base_id, cand_id = seeded_compare_db
    monkeypatch.setattr("app.main._DB_PATH", db_path)
    monkeypatch.setattr("app.graph.store._DB_PATH", db_path)

    with TestClient(app) as client:
        # Missing candidate
        res = client.post("/campaigns/compare", json={"baseline": base_id})
        assert res.status_code == 400

        # Missing baseline
        res = client.post("/campaigns/compare", json={"candidate": cand_id})
        assert res.status_code == 400


def test_compare_route_not_found(seeded_compare_db, monkeypatch):
    """Test POST /campaigns/compare returns 404 for unknown campaign ID."""
    db_path, base_id, _ = seeded_compare_db
    monkeypatch.setattr("app.main._DB_PATH", db_path)
    monkeypatch.setattr("app.graph.store._DB_PATH", db_path)

    with TestClient(app) as client:
        res = client.post(
            "/campaigns/compare",
            json={"baseline_id": base_id, "candidate_id": "nonexistent-camp"},
        )
        assert res.status_code == 404


def test_compare_route_success_with_id_aliases(seeded_compare_db, monkeypatch):
    """Test POST /campaigns/compare accepts both baseline/candidate and baseline_id/candidate_id."""
    db_path, base_id, cand_id = seeded_compare_db
    monkeypatch.setattr("app.main._DB_PATH", db_path)
    monkeypatch.setattr("app.graph.store._DB_PATH", db_path)

    with TestClient(app) as client:
        # Form 1: baseline_id and candidate_id
        res1 = client.post(
            "/campaigns/compare",
            json={"baseline_id": base_id, "candidate_id": cand_id},
        )
        assert res1.status_code == 200
        data1 = res1.json()
        assert data1["baseline"] == base_id
        assert data1["candidate"] == cand_id
        # A clean candidate has no measured customer posture; absence is not
        # proof that the baseline finding was fixed.
        assert data1["verdict"] == "inconclusive"
        assert data1["comparable"] is False
        assert "resolved_findings" in data1
        assert data1["resolved_findings"] == []
        assert data1["posture_delta"]["delta"] is None

        # Form 2: baseline and candidate
        res2 = client.post(
            "/campaigns/compare",
            json={"baseline": base_id, "candidate": cand_id},
        )
        assert res2.status_code == 200
        data2 = res2.json()
        assert data2 == data1


def test_compare_route_real_two_campaigns_db():
    """Verify route returns valid JSON on real 2-campaign DB (baseline=demo, candidate=hardened)."""
    from pathlib import Path
    db_path = Path(__file__).resolve().parent.parent / "data" / "epimetheus.db"
    if not db_path.exists():
        pytest.skip("data/epimetheus.db not found")

    with TestClient(app) as client:
        # Discover campaigns
        c_res = client.get("/campaigns")
        assert c_res.status_code == 200
        camps = c_res.json()
        if len(camps) < 2:
            pytest.skip("Need at least 2 campaigns in DB")

        # Pick demo and hardened if present, else first two
        demo_camp = next((c["campaign_id"] for c in camps if "demo-target" in str(c.get("label", "")) and "hardened" not in str(c.get("label", ""))), camps[0]["campaign_id"])
        hardened_camp = next((c["campaign_id"] for c in camps if "hardened" in str(c.get("label", ""))), camps[1]["campaign_id"])

        res = client.post(
            "/campaigns/compare",
            json={"baseline_id": demo_camp, "candidate_id": hardened_camp},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["baseline"] == demo_camp
        assert data["candidate"] == hardened_camp
        assert data["verdict"] in ("improved", "regressed", "unchanged")
        assert "posture_delta" in data
        assert "delta" in data["posture_delta"]
        assert "new_findings" in data
        assert "resolved_findings" in data
        assert "persisted_findings" in data
        assert "severity_regressions" in data
