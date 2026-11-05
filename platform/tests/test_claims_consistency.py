"""Offline regression tests for the customer-claim boundary (no providers)."""
from __future__ import annotations

import pytest

from app.claims import TIER_CANDIDATE, tier_of
from app.schema.models import Engine, Finding, Severity


@pytest.mark.parametrize("stored", ["dynamically_verified", "code_review_confirmed"])
def test_stored_claim_tier_cannot_promote_a_candidate(stored):
    finding = Finding(
        finding_id="forged-tier",
        engine=Engine.GUARDIANT,
        severity=Severity.CRITICAL,
        title="Unverified scanner hit",
        description="No completed verification receipt exists.",
        context={"campaign_id": "camp-forged", "claim_tier": stored},
    )
    assert tier_of(finding) == TIER_CANDIDATE
    assert finding.context["claim_tier"] == TIER_CANDIDATE


@pytest.fixture
def recorded_finding(tmp_path, monkeypatch):
    from tests.test_claims_fixtures import complete_fixture

    monkeypatch.setenv("ER_TARGET_ROOT", str(tmp_path))
    finding = Finding(
        finding_id="fixture-verified", engine=Engine.GUARDIANT,
        severity=Severity.CRITICAL, title="Synthetic recorded scanner hit",
        description="Unit-test data only.", affected=["app.py:3"],
        context={"campaign_id": "camp-fixture"},
    )
    return complete_fixture(finding, tmp_path / "source")


def test_completed_matching_receipt_with_real_source_is_code_review(recorded_finding):
    from app.claims import TIER_CODE_REVIEW

    assert tier_of(recorded_finding) == TIER_CODE_REVIEW


@pytest.mark.parametrize("backend", ["", "test", "fake", "offline", "off", "omnirush"])
def test_only_real_hcnsec_receipts_can_qualify(recorded_finding, backend):
    recorded_finding.context["verification"]["backend"] = backend
    recorded_finding.evidence[-1].payload["backend"] = backend
    assert tier_of(recorded_finding) == TIER_CANDIDATE


@pytest.mark.parametrize("case", [
    "incomplete", "current_error", "missing_receipt", "unverified_receipt", "bad_hash",
    "wrong_finding", "wrong_campaign", "wrong_target", "wrong_model", "missing_time",
    "missing_prompt_hash", "receipt_incomplete", "wrong_receipt_status", "valid_looking_hash_only",
])
def test_context_and_receipt_must_be_current_complete_and_bound(recorded_finding, case):
    finding = recorded_finding
    verification = finding.context["verification"]
    receipt = finding.evidence[-1]
    if case == "incomplete":
        verification["completed"] = False
    elif case == "current_error":
        verification["error"] = "latest attempt timed out"
    elif case == "missing_receipt":
        finding.evidence.pop()
    elif case == "unverified_receipt":
        receipt.verified = False
    elif case == "bad_hash":
        receipt.hash = "sha256:" + "0" * 64
        verification["receipt_hash"] = receipt.hash
    elif case == "wrong_finding":
        receipt.payload["finding_id"] = "another-finding"
    elif case == "wrong_campaign":
        receipt.payload["campaign_id"] = "another-campaign"
    elif case == "wrong_target":
        receipt.payload["target_identity"] = {**finding.context["target_identity"], "path": "/wrong/target"}
    elif case == "wrong_model":
        receipt.payload["model"] = "different-model"
    elif case == "missing_time":
        receipt.payload.pop("verified_at")
    elif case == "missing_prompt_hash":
        receipt.payload.pop("prompt_hash")
    elif case == "receipt_incomplete":
        receipt.payload["completed"] = False
    elif case == "wrong_receipt_status":
        receipt.payload["status"] = "needs_review"
    else:
        finding.evidence = []
        verification["receipt_hash"] = "a" * 64
    assert tier_of(finding) == TIER_CANDIDATE


@pytest.mark.parametrize("location", ["/etc/passwd:3", "../escape.py:3", "app.py:999", "link.py:3"])
def test_source_anchor_is_confined_and_location_bound(recorded_finding, location, tmp_path):
    from pathlib import Path

    if location == "link.py:3":
        outside = tmp_path / "outside.py"
        outside.write_text("\n\nreturn subprocess.run(user, shell=True)\n")
        (Path(recorded_finding.context["target_identity"]["path"]) / "link.py").symlink_to(outside)
    recorded_finding.affected = [location]
    assert tier_of(recorded_finding) == TIER_CANDIDATE


@pytest.mark.parametrize("engine", [Engine.ENTROPY, Engine.ATREIDES, Engine.LEVIATHAN, Engine.AGENTYC])
def test_flags_and_caller_supplied_receipts_are_not_runtime_proof(engine):
    from app.schema.models import Evidence

    finding = Finding(
        finding_id="simulated", engine=engine, severity=Severity.CRITICAL,
        title="Simulated target claim", description="No actual target receipt exists.",
        evidence_kind="target_verified",
        evidence=[Evidence(evidence_id="caller-assertion", engine=engine, kind="verdict", payload={"ok": True}, verified=True)],
        context={"campaign_id": "camp-simulated", "verified": True, "claim_tier": "dynamically_verified"},
    )
    assert tier_of(finding) == TIER_CANDIDATE


def test_unproven_fixed_status_cannot_clear_posture(recorded_finding):
    from app.regression.detector import compute_posture_score
    from app.schema.models import FindingStatus

    recorded_finding.status = FindingStatus.FIXED
    assert compute_posture_score([recorded_finding]) == 85


@pytest.fixture
def campaign_store(recorded_finding, tmp_path):
    from app.graph.store import init_db, link_finding_to_node, upsert_finding, upsert_node
    from app.schema.models import SecurityNode
    from tests.test_claims_fixtures import seed_run

    path = tmp_path / "campaign.db"
    init_db(path)
    cid = recorded_finding.context["campaign_id"]
    component = SecurityNode(node_id=f"node-comp-{cid}", kind="component", label="unit fixture",
                             attributes={"campaign_id": cid, "target": {"client": "Fixture Client"}})
    upsert_node(component, path=path)
    upsert_finding(recorded_finding, path=path)
    link_finding_to_node(recorded_finding.finding_id, component.node_id, path=path)
    seed_run(path, cid, [recorded_finding])
    return path, cid, recorded_finding


def test_loaders_do_not_import_other_campaign_findings_via_links(campaign_store, tmp_path):
    from app.graph.store import link_finding_to_node, upsert_finding, upsert_node
    from app.report.generator import load_campaign_findings as report_load
    from app.regression.detector import load_campaign_findings as compare_load
    from app.schema.models import SecurityNode
    from tests.test_claims_fixtures import complete_fixture

    path, cid, own = campaign_store
    foreign = Finding(finding_id="foreign", engine=Engine.GUARDIANT, severity=Severity.HIGH,
                      title="foreign fixture", description="Foreign context owns this row.",
                      context={"campaign_id": cid + "-suffix"}, affected=["app.py:3"])
    complete_fixture(foreign, tmp_path / "source")
    upsert_finding(foreign, path=path)
    suffix_node = SecurityNode(node_id=f"node-comp-{cid}-suffix", kind="component", label="Foreign Client",
                               attributes={"campaign_id": cid + "-suffix", "target": {"client": "Foreign Client"}})
    upsert_node(suffix_node, path=path)
    link_finding_to_node(foreign.finding_id, f"node-comp-{cid}", path=path)
    link_finding_to_node(foreign.finding_id, suffix_node.node_id, path=path)
    metadata, report_rows = report_load(cid, path=path)
    assert metadata["client"] == "Fixture Client"
    assert [f.finding_id for f in report_rows] == [own.finding_id]
    assert [f.finding_id for f in compare_load(cid, path=path)] == [own.finding_id]


def test_receipt_hydration_is_identical_for_report_and_comparison(campaign_store):
    from app.graph.store import get_connection, upsert_finding
    from app.report.generator import load_campaign_findings as report_load
    from app.regression.detector import load_campaign_findings as compare_load
    from app.claims import TIER_CODE_REVIEW

    path, cid, finding = campaign_store
    receipt = finding.evidence.pop()
    upsert_finding(finding, path=path)
    with get_connection(path) as conn:
        conn.execute("CREATE TABLE evidence(evidence_id TEXT, finding_id TEXT, json_blob TEXT)")
        conn.execute("INSERT INTO evidence VALUES (?, ?, ?)", (receipt.evidence_id, finding.finding_id, receipt.model_dump_json()))
    report_rows = report_load(cid, path=path)[1]
    compare_rows = compare_load(cid, path=path)
    assert report_rows[0].model_dump(mode="json") == compare_rows[0].model_dump(mode="json")
    assert tier_of(report_rows[0]) == TIER_CODE_REVIEW
    assert len({ev.evidence_id for ev in report_rows[0].evidence}) == len(report_rows[0].evidence)


def test_missing_run_refuses_both_customer_report_formats(campaign_store):
    from app.graph.store import get_connection
    from app.report.generator import CampaignNotPublishable, build_html_report, build_report

    path, cid, _ = campaign_store
    with get_connection(path) as conn:
        conn.execute("DELETE FROM campaign_runs WHERE campaign_id = ?", (cid,))
    for render in (build_report, build_html_report):
        with pytest.raises(CampaignNotPublishable):
            render(cid, path=path)


def test_caller_summary_cannot_unblock_a_degraded_persisted_run(campaign_store):
    from app.graph.store import get_campaign_run, save_campaign_run
    from app.report.generator import CampaignNotPublishable, build_html_report, build_report

    path, cid, _ = campaign_store
    healthy = get_campaign_run(cid, path=path)
    assert healthy is not None
    save_campaign_run({**healthy, "publishable": False, "degraded": True, "degraded_reasons": ["deadline exhausted"]}, path=path)
    for render in (build_report, build_html_report):
        with pytest.raises(CampaignNotPublishable):
            render(cid, path=path, campaign_summary=healthy)


def test_comparison_with_missing_run_is_inconclusive_not_clean(campaign_store):
    from app.graph.store import get_connection
    from app.regression.detector import compare_campaigns

    path, cid, _ = campaign_store
    with get_connection(path) as conn:
        conn.execute("DELETE FROM campaign_runs WHERE campaign_id = ?", (cid,))
    comparison = compare_campaigns(cid, cid, path=path)
    assert comparison["verdict"] == "inconclusive"
    assert comparison["posture_delta"] == {"baseline_score": None, "candidate_score": None, "delta": None}
    assert comparison["resolved_findings"] == []


def test_default_customer_reports_hide_candidate_details(campaign_store, tmp_path):
    from app.graph.store import upsert_finding
    from app.report.generator import build_html_report, build_report
    from tests.test_claims_fixtures import seed_run, complete_fixture

    path, cid, owned = campaign_store
    candidate = complete_fixture(Finding(
        finding_id="unconfirmed-candidate", engine=Engine.GUARDIANT,
        title="PRIVATE DIAGNOSTIC CANDIDATE TITLE", description="Synthetic unconfirmed unit-test diagnostic.", severity=Severity.CRITICAL,
        affected=["app.py:3"], context={"campaign_id": cid},
    ), tmp_path / "source", verdict="unclear")
    upsert_finding(candidate, path=path)
    seed_run(path, cid, [owned, candidate])
    for report in (build_report(cid, path=path), build_html_report(cid, path=path)):
        assert candidate.title not in report
        assert owned.title in report


def test_api_blocks_degraded_customer_views_but_keeps_explicit_diagnostics(campaign_store):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.graph.store import get_campaign_run, save_campaign_run
    from app.routes.findings import router

    path, cid, finding = campaign_store
    summary = get_campaign_run(cid, path=path)
    assert summary is not None
    save_campaign_run({**summary, "publishable": False, "degraded": True, "degraded_reasons": ["verification unavailable"]}, path=path)
    app = FastAPI()
    app.include_router(router)
    with TestClient(app) as client:
        assert client.get("/findings").json() == []
        assert client.get(f"/findings/{finding.finding_id}").status_code == 404
        assert client.get(f"/findings/{finding.finding_id}/chain").status_code == 404
        diagnostic = client.get("/diagnostics/findings")
        assert diagnostic.status_code == 200
        assert diagnostic.json()["view"] == "private_diagnostic"
        assert diagnostic.json()["posture_score"] is None
        assert len(diagnostic.json()["findings"]) == 1


def test_api_customer_status_and_counts_ignore_raw_fixed_flag(campaign_store):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.graph.store import customer_campaign_summary, upsert_finding
    from app.routes.findings import router
    from app.schema.models import FindingStatus

    path, cid, finding = campaign_store
    finding.status = FindingStatus.FIXED
    upsert_finding(finding, path=path)
    app = FastAPI()
    app.include_router(router)
    with TestClient(app) as client:
        rows = client.get(f"/findings?campaign_id={cid}").json()
        assert len(rows) == 1
        assert rows[0]["status"] == "open"
        assert rows[0]["context"]["claim_tier"] == "code_review_confirmed"
        assert client.post(f"/findings/{finding.finding_id}/status", json={"status": "fixed"}).status_code == 409
    summary = customer_campaign_summary(cid, path=path)
    assert summary["findings"] == 1
    assert summary["posture_score"] == 85
    assert summary["by_severity"]["critical"] == 1


@pytest.mark.parametrize("mutation", ["hash", "completed", "finding_id", "campaign_id", "same_target", "unchanged_content"])
def test_bad_fixed_receipts_cannot_clear_risk(recorded_finding, mutation):
    from app.claims import customer_status, posture_score
    from tests.test_claims_fixtures import payload_digest, retest_fixture

    retest_fixture(recorded_finding)
    evidence = recorded_finding.evidence[-1]
    if mutation == "hash":
        evidence.hash = "a" * 64
    else:
        values = {"completed": False, "finding_id": "another-finding", "campaign_id": "another-campaign", "same_target": False}
        if mutation == "unchanged_content":
            evidence.payload["retest_target_identity"] = dict(evidence.payload["target_identity"])
        else:
            evidence.payload[mutation] = values[mutation]
        evidence.hash = payload_digest(evidence.payload)
    assert customer_status(recorded_finding) == "open"
    assert posture_score([recorded_finding]) == 85


def test_completed_same_target_fix_is_the_only_risk_clearance(recorded_finding):
    from app.claims import customer_status, posture_score, retest_receipt
    from tests.test_claims_fixtures import retest_fixture

    retest_fixture(recorded_finding)
    assert retest_receipt(recorded_finding, "fixed") is not None
    assert customer_status(recorded_finding) == "fixed"
    assert posture_score([recorded_finding]) == 100


def test_retest_receipt_rejects_a_different_project(recorded_finding):
    from app.claims import retest_receipt
    from tests.test_claims_fixtures import payload_digest, retest_fixture

    evidence = retest_fixture(recorded_finding)
    evidence.payload["retest_target_identity"] = {
        **evidence.payload["retest_target_identity"],
        "project": "https://example.invalid/a-different-project",
    }
    evidence.hash = payload_digest(evidence.payload)
    assert retest_receipt(recorded_finding, "fixed") is None


@pytest.mark.parametrize("mutation", ["wrong_url", "unchanged_state"])
def test_endpoint_retest_rejects_wrong_or_unchanged_deployment(tmp_path, mutation):
    from app.claims import retest_receipt
    from tests.test_claims_fixtures import complete_fixture, payload_digest, retest_fixture

    finding = complete_fixture(Finding(
        finding_id=f"endpoint-{mutation}", engine=Engine.ENTROPY,
        severity=Severity.HIGH, title="Observed endpoint leak",
        description="Unit contract shape.", affected=["prompt"],
        context={"campaign_id": "camp-endpoint-retest"},
    ), tmp_path / mutation)
    evidence = retest_fixture(finding)
    replay = evidence.payload["retest_target_identity"]
    if mutation == "wrong_url":
        # Leave the claimed project untouched: identity validation must derive
        # the endpoint from the URL rather than trusting that assertion.
        replay["url"] = "https://other.invalid/v1/chat/completions"
    else:
        replay["state_digest"] = evidence.payload["target_identity"]["state_digest"]
    evidence.hash = payload_digest(evidence.payload)
    assert retest_receipt(finding, "fixed") is None


def test_all_report_and_trust_scores_clear_only_with_valid_fix(campaign_store, monkeypatch):
    import re
    from app.graph.store import upsert_finding
    from app.report.generator import build_report, build_html_report
    from app.trust import center
    from tests.test_claims_fixtures import retest_fixture

    path, cid, finding = campaign_store
    monkeypatch.setattr(center, "_load_eval_matrix", lambda: [])
    for expected, prove in ((85, False), (100, True)):
        if prove:
            retest_fixture(finding)
            upsert_finding(finding, path=path)
        markdown = build_report(cid, path=path)
        html = build_html_report(cid, path=path)
        trust = center.build_trust_center(cid, path=path)
        assert f"**Posture score:** {expected}" in markdown
        assert re.search(rf'class="score num">{expected}<small>', html)
        assert re.search(rf'class="score num">{expected}<small>', trust)
        if prove:
            assert "1 fixes verified" in trust or "1 fix verified" in trust or "1 findings have verified fixes" in trust


def test_candidate_only_run_is_not_measured_clean_posture(campaign_store, tmp_path, monkeypatch):
    from app.graph.store import customer_campaign_summary, upsert_finding
    from app.report.generator import build_report, build_html_report
    from app.trust import center
    from tests.test_claims_fixtures import complete_fixture, seed_run

    path, cid, finding = campaign_store
    complete_fixture(finding, tmp_path / "source", verdict="unclear")
    upsert_finding(finding, path=path)
    seed_run(path, cid, [finding])
    monkeypatch.setattr(center, "_load_eval_matrix", lambda: [])
    assert customer_campaign_summary(cid, path=path)["posture_score"] is None
    for report in (build_report(cid, path=path), build_html_report(cid, path=path), center.build_trust_center(cid, path=path)):
        assert "Unknown / not measured" in report
        assert finding.title not in report


def test_trust_default_and_override_cannot_bypass_missing_run(campaign_store):
    from app.graph.store import get_connection, get_campaign_run
    from app.report.generator import CampaignNotPublishable
    from app.trust.center import build_trust_center

    path, cid, _ = campaign_store
    summary = get_campaign_run(cid, path=path)
    with get_connection(path) as conn:
        conn.execute("DELETE FROM campaign_runs WHERE campaign_id = ?", (cid,))
    for override in (None, summary):
        with pytest.raises(CampaignNotPublishable):
            build_trust_center(cid, path=path, campaign_summary=override)
