"""W16 infrastructure regression tests.

This file is intentionally separate from the W15-owned test modules.
"""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def test_post_api_key_gate_blocks_and_allows_campaign(monkeypatch):
    monkeypatch.setenv("ER_API_KEY", "w16-test-key")

    async def fake_campaign(target):
        return {"findings": 0, "target": target}

    monkeypatch.setattr("app.routes.findings.run_campaign", fake_campaign)

    with TestClient(app) as client:
        blocked = client.post("/campaigns", json={"repo_path": "/tmp/target"})
        assert blocked.status_code == 401
        assert blocked.headers["www-authenticate"] == "Bearer"

        allowed = client.post(
            "/campaigns",
            json={"repo_path": "/tmp/target"},
            headers={"Authorization": "Bearer w16-test-key"},
        )
        assert allowed.status_code == 200
        assert allowed.json()["findings"] == 0

        # Read-only endpoints remain public while the gate is enabled.
        assert client.get("/health").status_code == 200
