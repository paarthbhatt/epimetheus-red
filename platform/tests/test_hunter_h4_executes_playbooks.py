"""H4 must execute the methodology router, not just Nuclei."""
from __future__ import annotations

import asyncio
from pathlib import Path
from types import SimpleNamespace

from app.hunter import agent_loop
from app.hunter.scope_guard import ScopeGuard, ScopePolicy
from app.schema.models import Engine, Evidence, Finding, Severity


def _scope():
    policy = ScopePolicy(allowed_hosts={"fixture.example"}, allowed_schemes={"https"}, burst=30, rate_limit_rps=0)
    policy.principals = [{"name": "attacker", "headers": {}}, {"name": "victim", "headers": {}}]
    return ScopeGuard(policy)


def _scope_without_principals():
    return ScopeGuard(ScopePolicy(allowed_hosts={"fixture.example"}, allowed_schemes={"https"}, burst=30, rate_limit_rps=0))


def _finding():
    return Finding(
        finding_id="fixture-idor",
        engine=Engine.HUNTER,
        severity=Severity.HIGH,
        title="Fixture IDOR",
        description="fixture",
        affected=["endpoint:/orders/1"],
        evidence=[
            Evidence(evidence_id="fixture-idor-attacker", kind="reproduction", engine=Engine.HUNTER, payload={"principal": "attacker", "request": {"url": "https://fixture.example/orders/1"}}),
            Evidence(evidence_id="fixture-idor-victim", kind="reproduction", engine=Engine.HUNTER, payload={"principal": "victim", "request": {"url": "https://fixture.example/orders/1"}}),
        ],
        context={"category": "authz"},
    )


def test_h4_calls_router_and_converts_playbook_output_to_candidate(monkeypatch, tmp_path: Path):
    calls: list[object] = []

    # Keep this fixture-only Hunter test offline even when the operator has
    # Omnirush configured locally. Verification behavior has its own tests.
    from app.verify.llm_verifier import Verdict

    class _OfflineBackend:
        name = "offline-test"
        model = "offline-test"

        def verify(self, prompt: str) -> Verdict:
            return Verdict("true_positive", 0.95, "fixture verdict", "high")

    monkeypatch.setattr("app.hunter.verify_bridge.OmnirushBackend", _OfflineBackend)

    async def fake_probe(targets, policy):
        return [{"url": targets[0], "status": 200}]

    async def fake_waf(target, policy, binaries_dir):
        return []

    async def fake_katana(target, policy, binaries_dir):
        return []

    async def fake_gobuster(target, policy, binaries_dir):
        return []

    async def fake_nuclei(target, policy, binaries_dir):
        return []

    def fake_router(ctx, vector):
        calls.append((ctx, vector))
        finding = _finding()
        receipt_id = "router-fixture-evidence"
        ctx.receipts.append({"receipt_id": receipt_id, "kind": "EVIDENCE", "finding_id": finding.finding_id})
        finding.context["hunter_receipts"] = [{"kind": "EVIDENCE", "finding_id": finding.finding_id, "receipt_id": receipt_id}]
        return [finding]

    async def fake_crtsh(domain, policy):
        return []

    async def fake_wayback(domain, policy, limit=500):
        return []

    monkeypatch.setattr("app.hunter.adapters.httpx_recon.probe", fake_probe)
    monkeypatch.setattr("app.hunter.adapters.wafw00f.detect", fake_waf)
    monkeypatch.setattr("app.hunter.adapters.katana.crawl", fake_katana)
    monkeypatch.setattr("app.hunter.adapters.gobuster.enumerate", fake_gobuster)
    monkeypatch.setattr("app.hunter.adapters.nuclei.scan", fake_nuclei)
    monkeypatch.setattr("app.hunter.playbook_router.run", fake_router)
    monkeypatch.setattr("app.hunter.adapters.crtsh.subdomains", fake_crtsh)
    monkeypatch.setattr("app.hunter.adapters.wayback.endpoints", fake_wayback)

    result = asyncio.run(
        agent_loop.run(
            "https://fixture.example",
            scope_guard=_scope(),
            binaries_dir=tmp_path,
            detailed=True,
            out_dir=tmp_path / "out",
        )
    )

    assert calls and calls[0][1] == "authz"
    assert result["candidate_count"] == 1
    assert result["status"] == "completed"


def test_h4_actual_idor_playbook_skips_without_second_principal(monkeypatch, tmp_path: Path):
    async def empty_probe(targets, policy):
        return []

    monkeypatch.setattr("app.hunter.adapters.httpx_recon.probe", empty_probe)
    monkeypatch.setattr("app.hunter.adapters.wafw00f.detect", lambda *args: asyncio.sleep(0))
    monkeypatch.setattr("app.hunter.adapters.katana.crawl", lambda *args: asyncio.sleep(0))
    monkeypatch.setattr("app.hunter.adapters.gobuster.enumerate", lambda *args: asyncio.sleep(0))
    monkeypatch.setattr("app.hunter.adapters.nuclei.scan", lambda *args: asyncio.sleep(0))
    monkeypatch.setattr("app.hunter.adapters.crtsh.subdomains", lambda *args: asyncio.sleep(0))
    monkeypatch.setattr("app.hunter.adapters.wayback.endpoints", lambda *args: asyncio.sleep(0))

    captured = []
    from app.hunter import playbook_router

    original = playbook_router.run

    def observe(ctx, vector):
        output = original(ctx, vector)
        captured.extend(ctx.receipts)
        return output

    monkeypatch.setattr("app.hunter.playbook_router.run", observe)
    result = asyncio.run(agent_loop.run("https://fixture.example", scope_guard=_scope_without_principals(), binaries_dir=tmp_path, detailed=True, out_dir=tmp_path / "out"))

    assert result["candidate_count"] == 0
    assert any(receipt.get("status") == "skipped_no_principals" for receipt in captured if isinstance(receipt, dict))


def test_unreceipted_playbook_finding_is_not_confirmed(monkeypatch, tmp_path: Path):
    async def empty(*args):
        return []

    monkeypatch.setattr("app.hunter.adapters.httpx_recon.probe", empty)
    monkeypatch.setattr("app.hunter.adapters.wafw00f.detect", empty)
    monkeypatch.setattr("app.hunter.adapters.katana.crawl", empty)
    monkeypatch.setattr("app.hunter.adapters.gobuster.enumerate", empty)
    monkeypatch.setattr("app.hunter.adapters.nuclei.scan", empty)
    monkeypatch.setattr("app.hunter.adapters.crtsh.subdomains", empty)
    monkeypatch.setattr("app.hunter.adapters.wayback.endpoints", empty)

    finding = _finding()

    def no_receipt_router(ctx, vector):
        return [finding]

    monkeypatch.setattr("app.hunter.playbook_router.run", no_receipt_router)
    result = asyncio.run(agent_loop.run("https://fixture.example", scope_guard=_scope(), binaries_dir=tmp_path, detailed=True, out_dir=tmp_path / "out"))

    assert result["candidate_count"] == 0


def test_h4_disabled_autonomy_with_no_nuclei_findings_completes(monkeypatch, tmp_path: Path):
    """The disabled-autonomy branch must not depend on a leaked loop variable."""
    async def empty(*args):
        return []

    monkeypatch.setattr("app.hunter.adapters.httpx_recon.probe", empty)
    monkeypatch.setattr("app.hunter.adapters.wafw00f.detect", empty)
    monkeypatch.setattr("app.hunter.adapters.katana.crawl", empty)
    monkeypatch.setattr("app.hunter.adapters.gobuster.enumerate", empty)
    monkeypatch.setattr("app.hunter.adapters.nuclei.scan", empty)
    monkeypatch.setattr("app.hunter.adapters.crtsh.subdomains", empty)
    monkeypatch.setattr("app.hunter.adapters.wayback.endpoints", empty)

    scope = _scope()
    scope.policy.full_autonomy = False
    result = asyncio.run(
        agent_loop.run(
            "https://fixture.example",
            scope_guard=scope,
            binaries_dir=tmp_path,
            detailed=True,
            out_dir=tmp_path / "out",
        )
    )

    assert result["status"] == "completed"
    assert result["candidate_count"] == 0
