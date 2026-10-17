"""Tests for the end-to-end lifecycle orchestrator (app.lifecycle).

Everything is faked: run_campaign, retest_campaign, discover_surface, report
renderers. No network, no real subprocesses, no engines.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from app import lifecycle
from app.graph.store import init_db, upsert_finding, upsert_node, upsert_edge, link_finding_to_node
from app.retest.executor import RetestUnavailable
from app.schema.models import Engine, Evidence, Finding, FindingStatus, SecurityNode, Severity


def make_finding(
    fid: str,
    engine: Engine = Engine.GUARDIANT,
    severity: Severity = Severity.HIGH,
    verification: str | None = "confirmed",
    context_extra: dict | None = None,
) -> Finding:
    context: dict = {"campaign_id": "camp-lc"}
    if verification:
        context["verification"] = {"status": verification, "confidence": 0.9, "backend": "fake"}
    if context_extra:
        context.update(context_extra)
    return Finding(
        finding_id=fid,
        engine=engine,
        severity=severity,
        title=f"Finding {fid}",
        description="desc",
        evidence=[
            Evidence(
                evidence_id=f"{fid}-ev1",
                kind="scan_output",
                engine=engine,
                hash="abc123",
                payload={"detail": "raw scan line"},
            )
        ],
        context=context,
        status=FindingStatus.OPEN,
    )


def fake_campaign_result(findings: list[Finding], **extra) -> dict:
    summary = {
        "campaign_id": "camp-lc",
        "findings": len(findings),
        "by_engine": {},
        "skipped_engines": [],
        "attack_paths": [],
        "cross_engine_chains": 0,
        "findings_detail": [f.model_dump(mode="json") for f in findings],
        "finding_objects": findings,  # test-injected shortcuts
    }
    summary.update(extra)
    return summary


def install_fakes(monkeypatch, findings: list[Finding], campaign_extra: dict | None = None,
                  retest_impl=None):
    calls: dict = {"discover": [], "campaign": [], "retest": []}

    async def fake_run_campaign(target, verify=False, **kw):
        calls["campaign"].append({"target": target, "verify": verify})
        return fake_campaign_result(findings, **(campaign_extra or {}))

    async def fake_retest(target=None, **kw):
        calls["retest"].append(target)
        if retest_impl:
            return retest_impl(target)
        return {"retested": 1, "fixed": 0, "still_vulnerable": 1, "unavailable": 0, "results": []}

    def fake_discover(repo_path):
        calls["discover"].append(str(repo_path))
        return {
            "endpoints": [{"id": "chat", "route": "/chat"}],
            "tools": [{"id": "refund"}],
            "policies": [],
            "data": [],
            "permissions": [],
            "flow": {"edges": []},
        }

    monkeypatch.setattr(lifecycle, "run_campaign", fake_run_campaign)
    monkeypatch.setattr(lifecycle, "retest_campaign", fake_retest)
    monkeypatch.setattr(lifecycle, "discover_surface", fake_discover)
    monkeypatch.setattr(lifecycle, "build_html_report", lambda cid, **kw: f"<html>report {cid}</html>")
    monkeypatch.setattr(lifecycle, "build_trust_center", lambda cid, **kw: f"<html>trust {cid}</html>")
    return calls


def run(coro):
    return asyncio.run(coro)


# ---- Routing matrix ----------------------------------------------------------

def test_routing_repo_only():
    profile = lifecycle.classify_target(lifecycle.build_target(repo_path="/x"))
    assert profile["types"] == ["repo"]
    assert "guardiant" in profile["engines"]
    for skipped in ("atreides", "entropy", "leviathan", "agentyc"):
        assert skipped in profile["skipped"]
        assert profile["skipped"][skipped]  # explicit reason, never empty


def test_routing_url_only():
    profile = lifecycle.classify_target(lifecycle.build_target(endpoint_url="https://stg.example.com/api"))
    assert "web_api_endpoint" in profile["types"]
    assert "entropy" in profile["engines"] and "leviathan" in profile["engines"]
    assert "guardiant" in profile["skipped"]
    assert "atreides" in profile["skipped"]


def test_routing_url_mcp_http():
    profile = lifecycle.classify_target(lifecycle.build_target(endpoint_url="https://stg.example.com/mcp"))
    assert profile["types"] == ["mcp_http_endpoint"]
    assert "atreides" in profile["engines"]


def test_routing_mcp_only():
    profile = lifecycle.classify_target(
        lifecycle.build_target(mcp_command=["node", "dist/index.js", "/allowed"])
    )
    assert profile["types"] == ["stdio_mcp"]
    assert "atreides" in profile["engines"] and "entropy" in profile["engines"]
    assert "leviathan" in profile["engines"]
    assert "guardiant" in profile["skipped"]


def test_routing_repo_and_url_both():
    profile = lifecycle.classify_target(
        lifecycle.build_target(repo_path="/x", endpoint_url="https://stg.example.com")
    )
    assert set(profile["types"]) == {"repo", "web_api_endpoint"}
    assert "guardiant" in profile["engines"]
    assert "entropy" in profile["engines"]
    assert "agentyc" in profile["skipped"]


def test_routing_trace_file(tmp_path):
    trace = tmp_path / "trace.json"
    trace.write_text(json.dumps([{"step": "tool_call", "tool": "refund"}]), encoding="utf-8")
    profile = lifecycle.classify_target(lifecycle.build_target(trace_file=str(trace)))
    assert profile["types"] == ["agent_trace"]
    assert "agentyc" in profile["engines"]
    assert "guardiant" in profile["skipped"]


# ---- Lifecycle end-to-end (faked) ---------------------------------------------

def test_repo_lifecycle_happy_path(monkeypatch, tmp_path):
    monkeypatch.setenv("GUARDIANT_ENABLE_AI", "1")
    db_path = tmp_path / "lc.db"
    init_db(db_path)
    findings = [make_finding("f1"), make_finding("f2", verification="needs_review")]
    calls = install_fakes(monkeypatch, findings)
    out_dir = tmp_path / "out"

    bundle = run(lifecycle.run_lifecycle(repo_path="/fake/repo", db_path=db_path, out_dir=out_dir))

    assert calls["discover"] == ["/fake/repo"]
    assert calls["campaign"][0]["verify"] is True
    assert bundle["campaign_id"] == "camp-lc"
    assert bundle["lifecycle_id"].startswith("life-")
    assert bundle["degraded"] is False
    assert bundle["target_profile"]["engines"].get("guardiant")
    assert set(bundle["stages"]) == {"discover", "attack", "verify", "fix", "retest", "prove", "watch"}
    # repo-only target is not live-retestable — recorded honestly
    assert bundle["stages"]["retest"]["status"] == "not_available"
    # only confirmed findings enter the client bundle
    assert [f["finding_id"] for f in bundle["confirmed_findings"]] == ["f1"]
    # fix guidance captured for confirmed findings
    assert len(bundle["stages"]["fix"]["guidance"]) == 1
    assert bundle["stages"]["fix"]["guidance"][0]["remediation"]
    # artifacts written
    arts = bundle["artifacts"]
    for key in ("report_html", "trust_center", "evidence_graph_json"):
        assert key in arts and Path(arts[key]).exists()
    graph = json.loads(Path(arts["evidence_graph_json"]).read_text(encoding="utf-8"))
    assert "nodes" in graph and "edges" in graph and "hash_chain" in graph
    # watch baseline recorded for future compare_campaigns
    assert bundle["stages"]["watch"]["baseline_campaign_id"] == "camp-lc"
    assert isinstance(bundle["stages"]["watch"]["posture_score"], int)


def test_attack_stage_reports_engines_from_campaign_result(monkeypatch, tmp_path):
    monkeypatch.setenv("GUARDIANT_ENABLE_AI", "1")
    db_path = tmp_path / "lc-engines.db"
    init_db(db_path)
    findings = [make_finding("f-engine", engine=Engine.GUARDIANT)]
    install_fakes(monkeypatch, findings, campaign_extra={"by_engine": {"guardiant": 1}})

    bundle = run(
        lifecycle.run_lifecycle(
            repo_path="/fake/repo",
            db_path=db_path,
            out_dir=tmp_path / "out",
        )
    )

    assert bundle["stages"]["attack"]["engines_run"] == ["guardiant"]


def test_degraded_propagation_static_fallback_only(monkeypatch, tmp_path):
    monkeypatch.setenv("GUARDIANT_ENABLE_AI", "1")
    db_path = tmp_path / "lc.db"
    init_db(db_path)
    findings = [
        make_finding("f1", context_extra={"guardiant_origin": "static_fallback"}),
        make_finding("f2", context_extra={"guardiant_origin": "static_fallback"}),
    ]
    install_fakes(monkeypatch, findings, campaign_extra={"guardiant_mode": "fallback_only"})

    bundle = run(lifecycle.run_lifecycle(repo_path="/fake/repo", db_path=db_path, out_dir=tmp_path / "out"))

    assert bundle["degraded"] is True
    assert bundle["degraded_reasons"]
    assert any("static" in r for r in bundle["degraded_reasons"])
    # findings are kept, not dropped
    assert len(bundle["confirmed_findings"]) == 2


def test_not_degraded_when_ai_mode_clean(monkeypatch, tmp_path):
    monkeypatch.setenv("GUARDIANT_ENABLE_AI", "1")
    db_path = tmp_path / "lc.db"
    init_db(db_path)
    install_fakes(monkeypatch, [make_finding("f1")], campaign_extra={"guardiant_mode": "cli"})
    bundle = run(lifecycle.run_lifecycle(repo_path="/fake/repo", db_path=db_path, out_dir=tmp_path / "out"))
    assert bundle["degraded"] is False
    assert bundle["degraded_reasons"] == []


def test_only_confirmed_findings_reach_bundle(monkeypatch, tmp_path):
    monkeypatch.setenv("GUARDIANT_ENABLE_AI", "1")
    db_path = tmp_path / "lc.db"
    init_db(db_path)
    findings = [
        make_finding("f-conf", verification="confirmed"),
        make_finding("f-review", verification="needs_review"),
        make_finding("f-fp", verification="suspected_fp"),
        make_finding("f-none", verification=None),
    ]
    install_fakes(monkeypatch, findings)
    bundle = run(lifecycle.run_lifecycle(repo_path="/fake/repo", db_path=db_path, out_dir=tmp_path / "out"))

    counts = bundle["stages"]["verify"]["counts"]
    assert counts == {"confirmed": 1, "needs_review": 1, "suspected_fp": 1, "unverified": 1}
    assert [f["finding_id"] for f in bundle["confirmed_findings"]] == ["f-conf"]
    prove = bundle["stages"]["prove"]
    assert prove["confirmed"] == 1 and prove["needs_review"] == 1 and prove["suspected_fp"] == 1


def test_retest_not_available_when_executor_raises(monkeypatch, tmp_path):
    db_path = tmp_path / "lc.db"
    init_db(db_path)

    def raise_unavailable(target):
        raise RetestUnavailable("endpoint no longer live")

    install_fakes(monkeypatch, [make_finding("f1", engine=Engine.ENTROPY)], retest_impl=raise_unavailable)
    bundle = run(lifecycle.run_lifecycle(endpoint_url="https://stg.example.com", db_path=db_path, out_dir=tmp_path / "out"))

    assert bundle["stages"]["retest"]["status"] == "not_available"
    assert "no longer live" in bundle["stages"]["retest"]["reason"]


def test_retest_runs_for_live_target(monkeypatch, tmp_path):
    db_path = tmp_path / "lc.db"
    init_db(db_path)
    calls = install_fakes(monkeypatch, [make_finding("f1", engine=Engine.ENTROPY)])
    bundle = run(lifecycle.run_lifecycle(endpoint_url="https://stg.example.com", db_path=db_path, out_dir=tmp_path / "out"))

    assert len(calls["retest"]) == 1
    assert bundle["stages"]["retest"]["status"] == "completed"
    assert bundle["stages"]["retest"]["retestable"] is True


def test_evidence_graph_export_with_hash_chain(monkeypatch, tmp_path):
    monkeypatch.setenv("GUARDIANT_ENABLE_AI", "1")
    db_path = tmp_path / "lc.db"
    init_db(db_path)
    # Put real graph content in the store so the export is non-trivial.
    upsert_node(SecurityNode(node_id="node-comp-camp-lc", kind="component", label="target"))
    upsert_node(SecurityNode(node_id="node-ep-chat", kind="endpoint", label="/chat"))
    upsert_edge("node-comp-camp-lc", "node-ep-chat", "exposes")
    f = make_finding("f1")
    upsert_finding(f, path=db_path)
    link_finding_to_node("f1", "node-ep-chat", path=db_path)

    install_fakes(monkeypatch, [f])
    bundle = run(lifecycle.run_lifecycle(repo_path="/fake/repo", db_path=db_path, out_dir=tmp_path / "out"))

    graph = bundle["stages"]["prove"]["evidence_graph"]
    node_ids = {n["node_id"] for n in graph["nodes"]}
    assert {"node-comp-camp-lc", "node-ep-chat"} <= node_ids
    assert any(e["relation"] == "exposes" for e in graph["edges"])
    chain = graph["hash_chain"]
    assert chain[0]["finding_id"] == "f1"
    assert chain[0]["links"][0]["hash"] == "abc123"
    assert len(chain[0]["links"][0]["chain_digest"]) == 64  # sha256 hex
    # artifact on disk matches inline export
    written = json.loads(Path(bundle["artifacts"]["evidence_graph_json"]).read_text(encoding="utf-8"))
    assert written["hash_chain"] == chain


def test_repo_without_ai_mode_fails_fast(monkeypatch, tmp_path):
    monkeypatch.delenv("GUARDIANT_ENABLE_AI", raising=False)
    with pytest.raises(lifecycle.AIModePolicyError) as exc:
        run(lifecycle.run_lifecycle(repo_path="/fake/repo", db_path=tmp_path / "lc.db", out_dir=tmp_path / "out"))
    assert "GUARDIANT_ENABLE_AI" in str(exc.value)


# ---- CLI ----------------------------------------------------------------------

def test_cli_argparse():
    from app import lifecycle_cli

    args = lifecycle_cli.build_parser().parse_args(
        ["--repo", "/x", "--url", "https://s/mcp", "--mcp-cmd", "node dist/index.js /allowed"]
    )
    assert args.repo == "/x"
    assert args.endpoint_url == "https://s/mcp"
    assert args.mcp_cmd == "node dist/index.js /allowed"
    assert args.out_dir == "reports/lifecycle"


def test_cli_fail_fast_env_check(monkeypatch, tmp_path, capsys):
    from app import lifecycle_cli

    monkeypatch.delenv("GUARDIANT_ENABLE_AI", raising=False)
    called = []
    monkeypatch.setattr(lifecycle_cli, "run_lifecycle", lambda **kw: called.append(1))
    rc = lifecycle_cli.main(["--repo", str(tmp_path)])
    assert rc == 2
    assert not called
    err = capsys.readouterr().err
    assert "GUARDIANT_ENABLE_AI" in err


def test_cli_prints_stage_table(monkeypatch, tmp_path, capsys):
    from app import lifecycle_cli

    monkeypatch.setenv("GUARDIANT_ENABLE_AI", "1")
    fake_bundle = {
        "lifecycle_id": "life-test",
        "campaign_id": "camp-lc",
        "target_profile": {"types": ["repo"], "engines": {"guardiant": "repo"}, "skipped": {}},
        "degraded": False,
        "degraded_reasons": [],
        "stages": {
            "discover": {"status": "completed"},
            "attack": {"status": "completed", "findings_total": 2, "engines_run": ["guardiant"]},
            "verify": {"status": "completed", "counts": {"confirmed": 1, "needs_review": 1, "suspected_fp": 0}},
            "fix": {"status": "completed", "guidance": [{"finding_id": "f1"}]},
            "retest": {"status": "not_available", "reason": "no live target"},
            "prove": {"status": "completed", "evidence_graph": {"nodes": [{"node_id": "n1"}]}},
            "watch": {"posture_score": 92, "baseline_campaign_id": "camp-lc"},
        },
        "confirmed_findings": [{"finding_id": "f1"}],
        "artifacts": {"report_html": "/tmp/r.html", "trust_center": "/tmp/t.html", "evidence_graph_json": "/tmp/g.json"},
    }
    seen: dict = {}

    async def fake_run(**kw):
        seen.update(kw)
        return fake_bundle

    monkeypatch.setattr(lifecycle_cli, "run_lifecycle", fake_run)
    rc = lifecycle_cli.main(["--repo", "/x", "--mcp-cmd", "node dist/index.js /allowed", "--db-path", "/tmp/x.db"])
    assert rc == 0
    assert seen["mcp_command"] == ["node", "dist/index.js", "/allowed"]
    out = capsys.readouterr().out
    for stage in ("discover", "attack", "verify", "fix", "retest", "prove", "watch"):
        assert stage in out
    assert "/tmp/g.json" in out
    assert "confirmed findings in client bundle: 1" in out
