"""Fixture verifier tests for the Hunter H7 bridge."""
from __future__ import annotations

from app.hunter.verify_bridge import verify_hunter_findings
from app.schema.models import Engine, Evidence, Finding, Severity
from app.verify.llm_verifier import Verdict


class FakeBackend:
    name = "fixture"
    model = "fixture-model"

    def __init__(self, verdict: Verdict):
        self.verdict = verdict

    def verify(self, prompt: str) -> Verdict:
        return self.verdict


def _finding():
    return Finding(
        finding_id="hunter-verify-1",
        engine=Engine.HUNTER,
        severity=Severity.HIGH,
        title="Fixture finding",
        description="fixture",
        affected=["https://target.example/api"],
        evidence=[Evidence(evidence_id="ev-1", kind="reproduction", engine=Engine.HUNTER, payload={"request": {"url": "https://target.example/api"}})],
    )


def test_bridge_uses_shared_verifier_and_preserves_needs_review():
    finding = _finding()
    result = verify_hunter_findings([finding], backend=FakeBackend(Verdict("true_positive", 0.50, "unclear", "high")))
    assert result[0].context["verification"]["status"] == "needs_review"


def test_bridge_does_not_confirm_when_backend_is_unavailable(monkeypatch):
    monkeypatch.setattr("app.hunter.verify_bridge.OmnirushBackend", lambda: (_ for _ in ()).throw(RuntimeError("fixture unavailable")))
    finding = _finding()
    result = verify_hunter_findings([finding])
    assert result[0].context["verification"]["status"] == "needs_review"
