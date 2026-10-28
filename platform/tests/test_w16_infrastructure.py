"""W16 infrastructure regression tests.

This file is intentionally separate from the W15-owned test modules.
"""
from __future__ import annotations

import subprocess
import sys
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.runtime.sandbox import DEFAULT_LIMITS, apply_resource_limits, sandbox_kwargs
from app.tenancy import Tenant, create_tenant, delete_tenant, get_tenant, list_tenants, update_tenant


def test_post_api_key_gate_blocks_and_allows_campaign(monkeypatch):
    monkeypatch.setenv("ER_API_KEY", "w16-test-key")

    async def fake_campaign(target):
        return {"campaign_id": "camp-w16-fixture", "findings": 0, "target": target}

    monkeypatch.setattr("app.routes.findings.run_campaign", fake_campaign)
    monkeypatch.setattr(
        "app.routes.findings.customer_campaign_summary",
        lambda campaign_id: {"campaign_id": campaign_id, "findings": 0},
    )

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

        # Health stays public; security data is never readable unauthenticated.
        assert client.get("/health").status_code == 200
        assert client.get("/findings").status_code == 401
        allowed_read = client.get(
            "/findings", headers={"Authorization": "Bearer w16-test-key"}
        )
        assert allowed_read.status_code == 200


def test_sandbox_limits_kill_a_runaway_process():
    limits = replace(DEFAULT_LIMITS, cpu_seconds=1)
    process = subprocess.Popen(
        [sys.executable, "-c", "while True: pass"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        **sandbox_kwargs(limits),
    )
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        raise AssertionError("sandbox did not stop the runaway process")
    assert process.returncode != 0


def test_sandbox_defaults_match_work_order():
    # Baseline work order was 512 MiB / 10 MiB / 64 fds / 1 process; commit
    # 299d1a8 raised the ceilings so the real Node-based Guardiant CLI does not
    # SIGABRT (V8 VA) or EMFILE in CI. Node needs virtual address space, more
    # descriptors for its ESM dependency tree, and worker-thread process slots.
    assert DEFAULT_LIMITS.address_space == 1536 * 1024 * 1024
    assert DEFAULT_LIMITS.cpu_seconds == 60
    assert DEFAULT_LIMITS.file_size == 16 * 1024 * 1024
    assert DEFAULT_LIMITS.open_files == 128
    assert DEFAULT_LIMITS.processes == 64


def test_tenant_crud(tmp_path: Path):
    db = tmp_path / "tenants.db"
    tenant = Tenant.new("tenant-a", "Acme", "/srv/acme")
    assert create_tenant(tenant, db) == tenant
    assert get_tenant("tenant-a", db) == tenant
    assert list_tenants(db) == [tenant]

    updated = Tenant(tenant.id, "Acme Security", "/srv/acme-v2", tenant.created_at)
    assert update_tenant(updated, db) == updated
    assert get_tenant("tenant-a", db) == updated
    assert delete_tenant("tenant-a", db) is True
    assert get_tenant("tenant-a", db) is None
    assert delete_tenant("tenant-a", db) is False
