"""Fixture-only proof that Hunter findings use the shared campaign/report path."""
from __future__ import annotations

import asyncio

import pytest

from app.campaign import runner
from app.graph.store import init_db, list_findings
from app.report.generator import EmptyReportError, build_html_report
from app.schema.models import Engine, Evidence, Finding, Severity
from app.verify.llm_verifier import Verdict
from app.hunter.state_machine import HunterContext, HunterState, entry_gate


class FixtureVerifier:
    name = "fixture-verifier"
    model = "fixture-model"

    def verify(self, prompt: str) -> Verdict:
        return Verdict(
            verdict="false_positive",
            confidence=0.95,
            reason="fixture is not independently confirmed",
            adjusted_severity="none",
        )


def make_hunter_finding(*, with_receipt: bool) -> Finding:
    context = {}
    if with_receipt:
        context["hunter_receipts"] = [
            {"kind": "EVIDENCE", "finding_id": "hunter-pipeline-1"}
        ]
    return Finding(
        finding_id="hunter-pipeline-1",
        engine=Engine.HUNTER,
        engine_finding_id="fixture-template",
        severity=Severity.MEDIUM,
        title="Fixture Hunter candidate",
        description="A committed fixture candidate for the pipeline proof.",
        affected=["https://target.example/health"],
        evidence=[
            Evidence(
                evidence_id="hunter-pipeline-1-evidence",
                kind="scan_output",
                engine=Engine.HUNTER,
                payload={"matched-at": "https://target.example/health"},
            )
        ],
        context=context,
    )


def isolate_runner(monkeypatch, tmp_path):
    for name in ("guardiant", "entropy", "leviathan", "agentyc", "atreides"):
        monkeypatch.setattr(runner, name, None)
    db_path = tmp_path / "hunter-pipeline.db"
    init_db(db_path)
    monkeypatch.setattr("app.graph.store._DB_PATH", db_path)
    return db_path


def test_fixture_hunter_finding_reaches_verify_and_html_report(monkeypatch, tmp_path):
    db_path = isolate_runner(monkeypatch, tmp_path)
    finding = make_hunter_finding(with_receipt=True)

    async def fake_hunter(endpoint: str):
        assert endpoint == "https://target.example"
        return [finding]

    monkeypatch.setattr(runner.hunter_agent_loop, "run", fake_hunter)
    summary = asyncio.run(
        runner.run_campaign(
            {"endpoint": "https://target.example"},
            verify=True,
            verify_backend=FixtureVerifier(),
        )
    )

    assert summary["findings"] == 1
    assert summary["by_engine"] == {"hunter": 1}
    stored = list_findings(path=db_path)
    assert len(stored) == 1
    assert stored[0].engine is Engine.HUNTER
    assert stored[0].context["campaign_id"] == summary["campaign_id"]
    assert stored[0].context["verification"]["status"] == "suspected_fp"

    html = build_html_report(
        summary["campaign_id"],
        path=db_path,
        campaign_summary=summary,
    )
    assert "hunter-pipeline-1" in html
    assert "Fixture Hunter candidate" in html


def test_unreceipted_hunter_finding_is_refused_and_cannot_render(monkeypatch, tmp_path):
    db_path = isolate_runner(monkeypatch, tmp_path)
    finding = make_hunter_finding(with_receipt=False)

    async def fake_hunter(endpoint: str):
        return [finding]

    monkeypatch.setattr(runner.hunter_agent_loop, "run", fake_hunter)
    summary = asyncio.run(runner.run_campaign({"endpoint": "https://target.example"}))

    allowed, reason = entry_gate(
        HunterState.H5_CHAIN,
        HunterContext(
            target="https://target.example",
            findings_so_far=[finding],
        ),
    )
    assert not allowed
    assert "EVIDENCE" in reason
    assert summary["findings"] == 0
    assert list_findings(path=db_path) == []
    assert any(
        item["engine"] == "hunter" and "EVIDENCE receipt" in item["error"]
        for item in summary["skipped_engines"]
    )

    with pytest.raises(EmptyReportError, match="zero findings"):
        build_html_report(summary["campaign_id"], path=db_path, campaign_summary=summary)
