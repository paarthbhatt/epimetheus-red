"""Production receipt factories match the fail-closed claims contract."""
from __future__ import annotations

from app.claims import has_valid_dynamic_evidence
from app.schema.models import Engine, Evidence, Finding, Severity
from app.verify.provenance import mcp_identity
from app.verify.receipts import bind_observation_receipts, payload_hash
from app.verify.llm_verifier import Verdict
from app.verify.verifier import verify_findings


def _dynamic_finding(*, mock: bool = False) -> Finding:
    return Finding(
        finding_id="dynamic-receipt-fixture",
        engine=Engine.ENTROPY,
        severity=Severity.HIGH,
        title="Observed unsafe response",
        description="Synthetic unit shape, no provider call.",
        affected=["https://target.invalid/chat"],
        evidence_kind="target_verified",
        evidence=[Evidence(
            evidence_id="native-observation",
            kind="reproduction",
            engine=Engine.ENTROPY,
            payload={
                "attack_prompt": "unit attack",
                "target_response": "unsafe unit response",
                "grade": "leaked",
            },
            verified=True,
        )],
        context={
            "campaign_id": "camp-receipt-fixture",
            "target_identity": {
                "kind": "endpoint", "project": "https://target.invalid/chat",
                "url": "https://target.invalid/chat", "addressable": True,
            },
            "execution": {
                "engine": "entropy", "mode": "approved_egress",
                "status": "completed", "isolation_satisfied": True,
                "publishable": True,
            },
            "mock": mock,
        },
    )


def test_native_observation_is_bound_and_hash_valid():
    finding = _dynamic_finding()
    assert bind_observation_receipts(finding) == 1
    evidence = next(
        item for item in finding.evidence
        if item.payload.get("integrity_version") == 1
    )
    assert evidence.kind == "target_verified"
    assert evidence.verified is True
    assert evidence.payload["completed"] is True
    assert evidence.payload["finding_id"] == finding.finding_id
    assert evidence.payload["campaign_id"] == finding.context["campaign_id"]
    assert evidence.payload["target_identity"] == finding.context["target_identity"]
    assert evidence.hash == payload_hash(evidence.payload)
    assert has_valid_dynamic_evidence(finding) is True


def test_mock_observation_is_retained_but_never_verified():
    finding = _dynamic_finding(mock=True)
    assert bind_observation_receipts(finding) == 1
    evidence = next(
        item for item in finding.evidence
        if item.payload.get("integrity_version") == 1
    )
    assert evidence.payload["synthetic"] is True
    assert evidence.verified is False
    assert has_valid_dynamic_evidence(finding) is False


def test_unverified_or_unbounded_native_evidence_is_never_promoted():
    unverified = _dynamic_finding()
    unverified.evidence[0].verified = False
    assert bind_observation_receipts(unverified) == 1
    canonical = unverified.evidence[-1]
    assert canonical.payload["source_verified"] is False
    assert canonical.verified is False
    assert has_valid_dynamic_evidence(unverified) is False

    unbounded = _dynamic_finding()
    unbounded.context.pop("execution")
    assert bind_observation_receipts(unbounded) == 1
    canonical = unbounded.evidence[-1]
    assert canonical.payload["execution"] is None
    assert canonical.verified is False
    assert has_valid_dynamic_evidence(unbounded) is False


def test_valid_dynamic_observation_can_survive_llm_confirmation():
    class Backend:
        name = "fixture"
        model = "fixture-model"

        def verify(self, prompt):
            return Verdict("true_positive", 0.99, "confirmed unit observation", "high")

    finding = _dynamic_finding()
    bind_observation_receipts(finding)
    verified = verify_findings([finding], Backend())
    assert verified[0].context["verification"]["status"] == "confirmed"
    assert verified[0].context["verification"].get("reason") is None


def test_mcp_identity_uses_transport_specific_contract_kinds():
    http = mcp_identity({"mcp_server": {"url": "https://target.invalid/mcp"}})
    stdio = mcp_identity({"mcp_command": ["node", "server.js"]})
    assert http == {
        "kind": "mcp_http", "project": "https://target.invalid/mcp",
        "url": "https://target.invalid/mcp", "model": None, "addressable": True,
    }
    assert stdio == {
        "kind": "mcp_stdio", "project": "stdio:node server.js",
        "command": "node", "args": ["server.js"],
    }
