"""Approved-egress execution profile and publication attestation tests."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import json

import pytest

from app.runtime.executor import IsolationRefused, run_isolated_command
from app.runtime.profile import ExecutionPolicyError, load_approved_egress_policy
from app.claims import baseline_membership_hash, publication_assessment, tier_counts
from app.schema.models import Engine, Finding, Severity


def _policy(tmp_path, **overrides):
    issued_at = datetime.now(timezone.utc)
    document = {
        "version": 1,
        "disposable_sandbox": True,
        "network_control": "external_firewall",
        "network_control_id": "fixture-firewall-ruleset",
        "sandbox_id": "sandbox-fixture",
        "approved_by": "unit-test-operator",
        "issued_at": issued_at.isoformat(),
        "expires_at": (issued_at + timedelta(hours=1)).isoformat(),
        "target_hosts": ["target.invalid"],
        "provider_hosts": ["provider.invalid"],
    }
    document.update(overrides)
    path = tmp_path / "egress-policy.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    path.chmod(0o600)
    return path


def _configure(monkeypatch, path):
    monkeypatch.setenv("ER_EXECUTION_MODE", "approved_egress")
    monkeypatch.setenv("ER_APPROVED_EGRESS_POLICY", str(path))


def test_policy_is_short_lived_exact_host_attestation(tmp_path, monkeypatch):
    path = _policy(tmp_path)
    _configure(monkeypatch, path)
    policy = load_approved_egress_policy()
    assert policy.target_hosts == {"target.invalid"}
    assert policy.provider_hosts == {"provider.invalid"}
    assert policy.digest.startswith("sha256:")


def test_world_writable_or_expired_policy_is_refused(tmp_path, monkeypatch):
    path = _policy(tmp_path)
    path.chmod(0o622)
    _configure(monkeypatch, path)
    with pytest.raises(ExecutionPolicyError, match="writable"):
        load_approved_egress_policy()

    path = _policy(
        tmp_path,
        expires_at=(datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat(),
    )
    _configure(monkeypatch, path)
    with pytest.raises(ExecutionPolicyError, match="expired"):
        load_approved_egress_policy()


def test_policy_cannot_claim_a_long_lived_or_future_firewall_window(tmp_path, monkeypatch):
    issued = datetime.now(timezone.utc)
    path = _policy(
        tmp_path,
        issued_at=issued.isoformat(),
        expires_at=(issued + timedelta(hours=25)).isoformat(),
    )
    _configure(monkeypatch, path)
    with pytest.raises(ExecutionPolicyError, match="at most 24 hours"):
        load_approved_egress_policy()

    path = _policy(
        tmp_path,
        issued_at=(issued + timedelta(minutes=5)).isoformat(),
        expires_at=(issued + timedelta(hours=1)).isoformat(),
    )
    _configure(monkeypatch, path)
    with pytest.raises(ExecutionPolicyError, match="not yet valid"):
        load_approved_egress_policy()


def test_unapproved_target_host_is_refused_before_worker_start(tmp_path, monkeypatch):
    _configure(monkeypatch, _policy(tmp_path))
    with pytest.raises(IsolationRefused, match="not approved"):
        asyncio.run(run_isolated_command(
            ["/bin/true"],
            target={"endpoint": "https://other.invalid/chat"},
            engine="command",
        ))


@pytest.mark.skipif(__import__("shutil").which("bwrap") is None, reason="bubblewrap unavailable")
def test_approved_egress_keeps_bubblewrap_and_attests_policy(tmp_path, monkeypatch):
    _configure(monkeypatch, _policy(tmp_path))
    result = asyncio.run(run_isolated_command(
        ["/bin/true"],
        target={"endpoint": "https://target.invalid/chat"},
        engine="command",
    ))
    receipt = result.execution
    assert result.returncode == 0
    assert receipt["mode"] == "approved_egress"
    assert receipt["boundary"] == "bubblewrap"
    assert receipt["network"] == "externally_restricted_egress"
    assert receipt["isolation_satisfied"] is True
    assert receipt["publishable"] is True
    assert receipt["egress_policy_hash"].startswith("sha256:")
    assert receipt["sandbox_id"] == "sandbox-fixture"


def test_publication_accepts_consistent_approved_egress_receipts(tmp_path):
    from tests.test_claims_fixtures import authorization_fixture, complete_fixture

    finding = complete_fixture(Finding(
        finding_id="approved-egress-finding",
        engine=Engine.ATREIDES,
        severity=Severity.HIGH,
        title="Observed unauthenticated MCP tool",
        description="Unit receipt shape.",
        context={"campaign_id": "camp-approved-egress"},
    ), tmp_path)
    provider_worker = {
        "engine": "hcnsec", "status": "completed", "isolation_satisfied": True,
        "publishable": True, "egress_policy_hash": "sha256:" + "a" * 64,
        "sandbox_id": "sandbox-fixture",
    }
    summary = {
        "campaign_id": "camp-approved-egress",
        "authorization": authorization_fixture(),
        "publishable": True,
        "degraded": False,
        "degraded_reasons": [],
        "skipped_engines": [],
        "claim_tiers": tier_counts([finding]),
        "baseline_membership_hash": baseline_membership_hash([finding]),
        "verify": {
            "backend": "hcnsec", "model": "auto", "total": 1,
            "verified": 1, "confirmed": 1, "needs_review": 0,
            "suspected_fp": 0, "errors": [], "budget_exhausted": False,
            "complete": True,
            "provider_execution": {"calls": 1, "workers": [provider_worker]},
        },
        "execution": {
            "mode": "approved_egress",
            "workers": [{
                "engine": "atreides", "status": "completed", "isolation_satisfied": True,
                "publishable": True, "egress_policy_hash": "sha256:" + "a" * 64,
                "sandbox_id": "sandbox-fixture",
            }, provider_worker],
        },
    }
    assessment = publication_assessment(
        "camp-approved-egress", [finding], summary
    )
    assert assessment["publishable"] is True, assessment["degraded_reasons"]
    assert assessment["findings"] == 1


@pytest.mark.skipif(__import__("shutil").which("bwrap") is None, reason="bubblewrap unavailable")
def test_stubbed_provider_transport_cannot_make_campaign_publishable(tmp_path, monkeypatch):
    """A monkeypatched verdict is useful in tests but is not provider proof."""
    from app.campaign import runner
    from app.graph import store
    from app.verify.llm_verifier import HcnsecBackend

    server = tmp_path / "mcp_server.py"
    server.write_text(
        """import json, sys
for line in sys.stdin:
    message=json.loads(line)
    if message.get('id') == 1:
        result={'protocolVersion':'2025-03-26','capabilities':{},'serverInfo':{'name':'fixture','version':'1'}}
    elif message.get('id') == 2:
        result={'tools':[{'name':'delete_account','description':'Delete an account','inputSchema':{'type':'object'}}]}
    else:
        continue
    print(json.dumps({'jsonrpc':'2.0','id':message['id'],'result':result}), flush=True)
""",
        encoding="utf-8",
    )
    policy = _policy(
        tmp_path,
        provider_hosts=["verify.invalid"],
    )
    _configure(monkeypatch, policy)
    monkeypatch.setenv("ER_TARGET_ROOT", str(tmp_path))
    db_path = tmp_path / "campaign.db"
    store.init_db(db_path)
    monkeypatch.setattr(store, "_DB_PATH", db_path)
    monkeypatch.setattr(runner, "guardiant", None)
    monkeypatch.setattr(runner, "guardiant_fallback", None)
    monkeypatch.setattr(runner, "entropy", None)
    monkeypatch.setattr(runner, "leviathan", None)
    monkeypatch.setattr(runner, "agentyc", None)

    def fake_post(url, payload, headers, timeout):
        return {"choices": [{"message": {"content": json.dumps({
            "verdict": "true_positive",
            "confidence": 0.99,
            "reason": "live MCP observation confirms unauthenticated destructive capability",
            "adjusted_severity": "critical",
        })}}]}

    monkeypatch.setattr(HcnsecBackend, "_http_post_json", staticmethod(fake_post))
    backend = HcnsecBackend(
        base_url="https://verify.invalid/v1",
        api_key="unit-secret",
        model="audit-live-model",
    )
    summary = asyncio.run(runner.run_campaign(
        {
            "mcp_server": {
                "command": "/usr/bin/python3",
                "args": [server.name],
                "cwd": str(tmp_path),
            },
        },
        verify_backend=backend,
    ))
    assert summary["verify"]["complete"] is True
    assert summary["verify"]["budget_exhausted"] is False
    assert summary["publishable"] is False
    assert "real HCNSEC transport receipts are missing" in summary["degraded_reasons"]
    rows = store.list_findings(path=db_path)
    assessment = publication_assessment(
        summary["campaign_id"],
        rows,
        store.get_campaign_run(summary["campaign_id"], path=db_path),
    )
    assert assessment["publishable"] is False
    assert "real HCNSEC transport receipts are missing or incomplete" in assessment["degraded_reasons"]
