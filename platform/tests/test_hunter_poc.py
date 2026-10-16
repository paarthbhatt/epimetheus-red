"""PoC generation is replay-only and never performs network I/O."""
from __future__ import annotations

from app.hunter.poc import attach_pocs, generate_poc
from app.schema.models import Engine, Evidence, Finding, Severity


def _finding(status: str = "confirmed") -> Finding:
    return Finding(
        finding_id="hunter-poc-1",
        engine=Engine.HUNTER,
        severity=Severity.HIGH,
        title="Fixture confirmed finding",
        description="fixture",
        affected=["https://target.example/api"],
        evidence=[Evidence(evidence_id="ev-1", kind="reproduction", engine=Engine.HUNTER, payload={"request": {"method": "GET", "url": "https://target.example/api", "headers": {"Cookie": "secret"}}})],
        context={"verification": {"status": status, "confidence": 0.95}},
    )


def test_confirmed_finding_gets_redacted_non_destructive_poc():
    finding = _finding()

    record = generate_poc(finding)

    assert record and record["executed"] is False
    assert record["non_destructive"] is True
    assert "[REDACTED]" in record["curl"]
    assert "poc" not in finding.context
    assert attach_pocs([finding]) == [finding]
    assert finding.context["poc"]["curl"] == record["curl"]


def test_unconfirmed_finding_gets_no_poc():
    finding = _finding("needs_review")
    assert generate_poc(finding) is None
    assert attach_pocs([finding])[0].context.get("poc") is None
