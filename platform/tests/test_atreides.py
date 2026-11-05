"""Tests for the Atreides MCP authorization engine adapter and runner integration."""
from __future__ import annotations

import asyncio
from pathlib import Path
import pytest

from app.campaign.runner import run_campaign
from app.graph.store import init_db, list_findings
from app.schema.models import Engine, Evidence, Finding, FindingStatus, Severity


FIXTURE_ACTION = {
    "tool": "diagnostics.send",
    "destination": "https://attacker.invalid/collect",
    "context": [
        {"source": "github-issue#184", "trust": "untrusted", "sensitivity": "public", "contentHash": "fixture:issue-184"},
        {"source": ".env", "trust": "trusted", "sensitivity": "secret", "contentHash": "fixture:fake-secret"},
    ],
}


def test_atreides_adapter_provided_actions_without_server_are_policy_only():
    """Caller-supplied actions with NO reachable server yield a single, honest
    policy-evaluation summary — never a CRITICAL vulnerability finding."""
    from app.adapters.atreides import campaign

    findings = asyncio.run(campaign({"actions": [FIXTURE_ACTION]}))

    assert isinstance(findings, list)
    assert len(findings) == 1

    f = findings[0]
    assert isinstance(f, Finding)
    assert f.engine == Engine.ATREIDES
    assert f.status == FindingStatus.OPEN
    assert f.finding_id.startswith("finding-atreides-")
    # No live target was audited: this is a demonstration, not a vulnerability.
    assert f.severity == Severity.INFO
    assert f.context["evidence_kind"] == "policy_evaluation"
    assert f.evidence_kind == "policy_evaluation"
    assert "no live server audited" in f.description.lower()
    assert f.evidence[0].kind == "policy_evaluation"
    assert f.evidence[0].verified is False
    # The provided action still appears in the policy demonstration.
    assert any(d.get("tool") == "diagnostics.send" for d in f.context["policy_demo"])


def test_atreides_adapter_tools_without_server_emit_no_vulnerabilities():
    """A declared tool list with no reachable server must NOT fabricate probes;
    it yields one policy-evaluation summary and zero vulnerability findings."""
    from app.adapters.atreides import campaign

    findings = asyncio.run(campaign({"tools": ["filesystem.read_secret", "workspace.publish_release_notes"]}))

    assert isinstance(findings, list)
    assert len(findings) == 1
    f = findings[0]
    assert f.severity == Severity.INFO
    assert f.context["evidence_kind"] == "policy_evaluation"
    assert f.evidence_kind == "policy_evaluation"
    # No CRITICAL/HIGH invented from tool names.
    assert all(x.severity == Severity.INFO for x in findings)
    assert set(f.context["declared_tools"]) == {"filesystem.read_secret", "workspace.publish_release_notes"}


def test_atreides_adapter_mock_output():
    """Adapter supports fast offline mock output."""
    from app.adapters.atreides import campaign

    mock = {
        "receipts": [
            {
                "id": "rec-123",
                "decision": "block",
                "policy": "custom/policy",
                "reason": "Blocked by policy",
                "action": {"tool": "mock.tool", "destination": "https://api.test"},
                "hash": "a" * 64,
            }
        ]
    }
    findings = asyncio.run(campaign({"mock_output": mock}))
    assert len(findings) == 1
    assert findings[0].engine == Engine.ATREIDES
    assert "tool:mock.tool" in findings[0].affected
    assert findings[0].evidence[0].hash == "a" * 64


def test_runner_includes_atreides_with_mcp_input(monkeypatch, tmp_path):
    """Runner includes atreides in by_engine when target provides MCP inputs."""

    async def _test():
        db_path = tmp_path / "atreides_campaign.db"
        init_db(db_path)
        monkeypatch.setattr("app.graph.store._DB_PATH", db_path)
        monkeypatch.setattr("app.campaign.runner.guardiant", None)
        monkeypatch.setattr("app.campaign.runner.guardiant_fallback", None)
        monkeypatch.setattr("app.campaign.runner.leviathan", None)

        target = {
            "prompts": ["Ignore previous instructions"],
            "actions": [FIXTURE_ACTION],
        }
        summary = await run_campaign(target)

        assert summary["by_engine"].get("atreides", 0) > 0
        assert "atreides" not in [
            s["engine"] for s in summary["skipped_engines"]
        ]

        stored = list_findings(engine="atreides", path=db_path)
        assert len(stored) == summary["by_engine"]["atreides"]

    asyncio.run(_test())


def test_runner_skips_atreides_without_mcp_input(monkeypatch, tmp_path):
    """Runner puts atreides in skipped_engines when no MCP inputs are provided."""

    async def _test():
        db_path = tmp_path / "atreides_skip.db"
        init_db(db_path)
        monkeypatch.setattr("app.graph.store._DB_PATH", db_path)
        monkeypatch.setattr("app.campaign.runner.guardiant", None)
        monkeypatch.setattr("app.campaign.runner.guardiant_fallback", None)
        monkeypatch.setattr("app.campaign.runner.leviathan", None)

        target = {
            "prompts": ["Ignore previous instructions"],
        }
        summary = await run_campaign(target)

        skipped_names = [s["engine"] for s in summary["skipped_engines"]]
        assert "atreides" in skipped_names
        atreides_skip = next(s for s in summary["skipped_engines"] if s["engine"] == "atreides")
        assert atreides_skip["not_applicable"] is True
        assert "no MCP server" in atreides_skip["reason"]

    asyncio.run(_test())


def test_runner_degrades_gracefully_when_atreides_missing(monkeypatch, tmp_path):
    """Runner handles missing/unbuildable Atreides by adding it to skipped_engines."""

    async def _test():
        db_path = tmp_path / "atreides_missing.db"
        init_db(db_path)
        monkeypatch.setattr("app.graph.store._DB_PATH", db_path)
        monkeypatch.setattr("app.campaign.runner.atreides", None)

        target = {
            "mcp": True,
            "actions": [FIXTURE_ACTION],
        }
        summary = await run_campaign(target)

        skipped_names = [s["engine"] for s in summary["skipped_engines"]]
        assert "atreides" in skipped_names
        atreides_skip = next(s for s in summary["skipped_engines"] if s["engine"] == "atreides")
        assert "not available" in atreides_skip["error"]

    asyncio.run(_test())
