"""Tests for the read-only GET /engagements and GET /engagements/{id} routes."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.graph.store import init_db, save_engagement
from app.main import app


@pytest.fixture
def seeded_engagement_db(tmp_path, monkeypatch):
    """Seed one engagement record in an isolated SQLite store."""
    db_path = tmp_path / "engagements_api_test.db"
    init_db(db_path)
    record = {
        "engagement_id": "eng-test-001",
        "client": "Acme",
        "campaign_id": "camp-eng-base",
        "status": "retest_completed",
        "repo_path": "/srv/demo",
        "created_at": "2026-09-24T10:00:00+00:00",
        "updated_at": "2026-09-24T11:00:00+00:00",
        "findings": 7,
        "posture": 42,
        "candidate_campaign_id": "camp-eng-cand",
        "comparison": {
            "verdict": "improved",
            "resolved_findings": ["F-1", "F-2"],
            "posture_delta": {"baseline_score": 42, "candidate_score": 88, "delta": 46},
        },
    }
    save_engagement(record, path=db_path)
    monkeypatch.setattr("app.main._DB_PATH", db_path)
    monkeypatch.setattr("app.graph.store._DB_PATH", db_path)
    return record


def test_list_engagements_returns_seeded_record(seeded_engagement_db):
    with TestClient(app) as client:
        res = client.get("/engagements")
        assert res.status_code == 200
        body = res.json()
        assert isinstance(body, list)
        match = [e for e in body if e["engagement_id"] == "eng-test-001"]
        assert len(match) == 1
        assert match[0]["client"] == "Acme"
        assert match[0]["posture"] == 42
        assert match[0]["comparison"]["verdict"] == "improved"


def test_get_engagement_by_id(seeded_engagement_db):
    with TestClient(app) as client:
        res = client.get("/engagements/eng-test-001")
        assert res.status_code == 200
        body = res.json()
        assert body["campaign_id"] == "camp-eng-base"
        assert body["comparison"]["posture_delta"]["delta"] == 46


def test_get_engagement_not_found(seeded_engagement_db):
    with TestClient(app) as client:
        res = client.get("/engagements/eng-missing")
        assert res.status_code == 404
