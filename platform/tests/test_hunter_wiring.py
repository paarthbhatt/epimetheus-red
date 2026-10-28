"""No-network tests for Hunter lifecycle routing, campaign wiring, and CLI."""
from __future__ import annotations

import asyncio

import pytest

from app import hunter_cli, lifecycle
from app.campaign import runner
from app.graph.store import init_db, list_findings
from app.schema.models import Engine, Evidence, Finding, Severity


def test_url_only_routes_hunter_but_repo_only_does_not() -> None:
    url_profile = lifecycle.classify_target(
        lifecycle.build_target(endpoint_url="https://example.com")
    )
    assert url_profile["engines"]["hunter"] == (
        "live web endpoint provided; Hunter runs recon + candidate scanning"
    )

    repo_profile = lifecycle.classify_target(lifecycle.build_target(repo_path="/repo"))
    assert "hunter" not in repo_profile["engines"]


def test_mcp_target_routes_atreides_not_hunter() -> None:
    profile = lifecycle.classify_target(
        lifecycle.build_target(endpoint_url="https://example.com/mcp")
    )
    assert "atreides" in profile["engines"]
    assert "hunter" not in profile["engines"]


def test_runner_degrades_when_hunter_raises(monkeypatch, tmp_path) -> None:
    async def broken_hunter(endpoint: str):
        raise RuntimeError("fixture hunter failure")

    monkeypatch.setattr(runner.hunter_agent_loop, "run", broken_hunter)
    for name in ("guardiant", "entropy", "leviathan", "agentyc", "atreides"):
        monkeypatch.setattr(runner, name, None)
    db_path = tmp_path / "campaign.db"
    init_db(db_path)
    monkeypatch.setattr("app.graph.store._DB_PATH", db_path)

    summary = asyncio.run(runner.run_campaign({"endpoint": "https://example.com"}))

    assert summary["campaign_id"].startswith("camp-")
    skipped = [item for item in summary["skipped_engines"] if item["engine"] == "hunter"]
    assert skipped and "fixture hunter failure" in skipped[0]["error"]
    assert skipped[0].get("degraded") is True
    assert summary["findings"] == 0


def test_runner_persists_hunter_findings_with_other_engine_results(monkeypatch, tmp_path) -> None:
    finding = Finding(
        finding_id="hunter-fixture-1",
        engine=Engine.HUNTER,
        severity=Severity.MEDIUM,
        title="Fixture candidate",
        description="A scanner candidate from a committed fixture.",
        affected=["https://example.com/health"],
        evidence=[
            Evidence(
                evidence_id="hunter-fixture-1-ev",
                kind="scan_output",
                engine=Engine.HUNTER,
                payload={"fixture": True},
            )
        ],
        context={
            "hunter_receipts": [
                {"kind": "EVIDENCE", "finding_id": "hunter-fixture-1"}
            ]
        },
    )

    async def fake_hunter(endpoint: str):
        assert endpoint == "https://example.com"
        return [finding]

    monkeypatch.setattr(runner.hunter_agent_loop, "run", fake_hunter)
    for name in ("guardiant", "entropy", "leviathan", "agentyc", "atreides"):
        monkeypatch.setattr(runner, name, None)
    db_path = tmp_path / "campaign.db"
    init_db(db_path)
    monkeypatch.setattr("app.graph.store._DB_PATH", db_path)

    summary = asyncio.run(runner.run_campaign({"endpoint": "https://example.com"}))

    assert summary["by_engine"] == {"hunter": 1}
    assert list_findings(path=db_path)[0].finding_id == "hunter-fixture-1"


def test_cli_help_works() -> None:
    with pytest.raises(SystemExit) as exc_info:
        hunter_cli.main(["--help"])
    assert exc_info.value.code == 0


def test_cli_scope_denial_is_nonzero_and_clear(capsys) -> None:
    rc = hunter_cli.main(["--url", "https://127.0.0.1/admin"])

    captured = capsys.readouterr()
    assert rc != 0
    assert "SCOPE DENIED" in captured.out
    assert "SCOPE DENIED" in captured.err
