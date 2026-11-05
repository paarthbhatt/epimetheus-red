"""Engagement Orchestrator for Epimetheus Red.

Automates the complete Day-1 -> Day-3 engagement lifecycle:
1. Asset & attack-surface discovery (discover_surface)
2. Security assessment campaign execution (run_campaign)
3. Deliverables compilation: Assessment Report (Markdown/HTML) & Public Trust Center
4. Engagement audit trail persistence in the security graph database
5. Fix retesting & continuous regression detection (retest_campaign + compare_campaigns)
"""
from __future__ import annotations

import asyncio
import concurrent.futures
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
from typing import Any
import uuid

try:
    from app.engagement.preflight import (
        PreflightNotSatisfied,
        assert_ready as _preflight_assert_ready,
        authorization_receipt as _authorization_receipt,
    )
    from app.engagement.verify_hook import resolve_verify_backend
    from app.discovery.scanner import discover_surface
    from app.campaign.runner import run_campaign
    from app.retest.executor import retest_campaign
    from app.regression.detector import (
        compare_campaigns,
    )
    from app.report.generator import build_report, build_html_report
    from app.trust.center import build_trust_center
    from app.graph.store import (
        customer_campaign_summary,
        get_engagement,
        init_db,
        list_findings,
        save_engagement,
    )
    from app.schema.models import SecurityNode
except ImportError:  # pragma: no cover
    from engagement.preflight import (
        PreflightNotSatisfied,
        assert_ready as _preflight_assert_ready,
        authorization_receipt as _authorization_receipt,
    )
    from engagement.verify_hook import resolve_verify_backend
    from discovery.scanner import discover_surface
    from campaign.runner import run_campaign
    from retest.executor import retest_campaign
    from regression.detector import (
        compare_campaigns,
    )
    from report.generator import build_report, build_html_report
    from trust.center import build_trust_center
    from graph.store import (
        customer_campaign_summary,
        get_engagement,
        init_db,
        list_findings,
        save_engagement,
    )
    from schema.models import SecurityNode


def _slug(val: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", str(val).strip()).strip("-").lower()
    return s or "client"


class PostureDelta(int):
    """Integer representation of posture delta supporting dict-like key access."""

    def __new__(cls, val: int, data: dict[str, Any] | None = None):
        obj = super().__new__(cls, val)
        obj.data = data or {}
        return obj

    def __getitem__(self, key: str) -> Any:
        return self.data[key]

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)


class ResolvedFindings(list):
    """List of resolved finding IDs supporting int comparison against count."""

    def __ge__(self, other: Any) -> bool:
        if isinstance(other, int):
            return len(self) >= other
        return super().__ge__(other)

    def __gt__(self, other: Any) -> bool:
        if isinstance(other, int):
            return len(self) > other
        return super().__gt__(other)


class EngagementResult(dict):
    """Result dictionary from engagement actions supporting both sync and await usage."""

    def __await__(self):
        async def _coro():
            return self

        return _coro().__await__()


async def _async_run_engagement(
    repo_path: str | Path,
    client_name: str,
    output_dir: str | Path | None = None,
    path: str | Path | None = None,
    log_callback: Any | None = None,
    preflight_receipt: dict[str, Any] | None = None,
) -> EngagementResult:
    """Async execution of run_engagement."""
    init_db(path)
    repo = Path(repo_path).resolve()
    if not repo.exists():
        raise FileNotFoundError(f"Target repository path '{repo_path}' does not exist")

    def _log(msg: str):
        if log_callback:
            log_callback(msg)
        else:
            print(msg)

    # Stage 1: Asset & attack-surface discovery
    _log(f"[Stage 1/4] Discovering attack surface in {repo}...")
    manifest = discover_surface(str(repo))

    # Stage 2: Automated attack campaign
    _log(f"[Stage 2/4] Executing security assessment campaign for {client_name}...")
    campaign_target = {
        "repo_path": str(repo),
        "manifest": manifest,
        "client": client_name,
        "authorization_receipt": preflight_receipt,
    }
    # LLM verification rides the SAME code path as run_lifecycle: the campaign
    # runner's inline verify stage (app/verify/verifier.verify_findings with
    # HcnsecBackend built strictly from HCNSEC_* env). There is exactly one
    # implementation of the summarize/skip/gate logic, and it lives in the
    # runner — the orchestrator only reports what the runner recorded.
    campaign_summary = await run_campaign(
        campaign_target, verify=True, verify_backend=resolve_verify_backend()
    )
    verify_summary = campaign_summary.get("verify") or {}
    if verify_summary.get("skipped") and os.environ.get("VERIFY_BACKEND", "").strip():
        verify_summary = {
            **verify_summary,
            "reason": (
                f"VERIFY_BACKEND={os.environ['VERIFY_BACKEND'].strip()} requested "
                f"but backend unavailable: {verify_summary.get('reason', '')}"
            ),
        }
    campaign_id = campaign_summary["campaign_id"]
    if verify_summary.get("skipped"):
        _log(f"[Stage 2/4] LLM verification skipped: {verify_summary.get('reason', 'no backend configured')}")
    else:
        _log(
            "[Stage 2/4] LLM verification complete: "
            f"{verify_summary.get('confirmed', 0)} confirmed / "
            f"{verify_summary.get('needs_review', 0)} needs review / "
            f"{verify_summary.get('suspected_fp', 0)} suspected FP "
            f"(backend: {verify_summary.get('backend', 'unknown')})"
        )

    # Stage 3: Assessment Report & Public Trust Center compilation
    _log(f"[Stage 3/4] Generating assessment report and trust center for {campaign_id}...")
    if output_dir is not None:
        out_dir = Path(output_dir).resolve()
    else:
        out_dir = Path("reports").resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    client_slug = _slug(client_name)
    engagement_id = f"eng-{uuid.uuid4().hex[:12]}"

    report_file = out_dir / f"{client_slug}_{campaign_id}_report.md"
    trust_file = out_dir / f"{client_slug}_{campaign_id}_trust.html"

    report_md = build_report(
        campaign_id,
        client=client_name,
        target=str(repo),
        path=path,
        # Flow the verify outcome (verdicts + honest skip) into the report the
        # same way the report generator consumes lifecycle's campaign summary.
        # Deliberately excludes a raw 'findings' count: the campaign total
        # includes posture findings, which the report renders separately, and
        # publication gate 1 compares that number against rendered findings.
        # The full run record: verification outcome, degraded reasons,
        # publishability and claim-tier counts. A degraded run raises
        # CampaignNotPublishable here instead of shipping a caveated report.
        campaign_summary=campaign_summary,
    )
    trust_html = build_trust_center(campaign_id, path=path, require_attestation=True)
    customer_summary = customer_campaign_summary(campaign_id, path=path)
    findings_count = int(customer_summary["findings"])
    posture_score = customer_summary["posture_score"]

    report_file.write_text(report_md, encoding="utf-8")
    trust_file.write_text(trust_html, encoding="utf-8")

    # Stage 4: Persist engagement audit record to graph database
    _log(f"[Stage 4/4] Persisting engagement record {engagement_id} to graph database...")
    now_iso = datetime.now(timezone.utc).isoformat()
    record = {
        "engagement_id": engagement_id,
        "client": client_name,
        "campaign_id": campaign_id,
        "status": "baseline_published",
        "repo_path": str(repo),
        "created_at": now_iso,
        "updated_at": now_iso,
        "report_path": str(report_file),
        "trust_path": str(trust_file),
        "findings": findings_count,
        "posture": posture_score,
        "verify": verify_summary,
        "publication": customer_summary,
        "preflight_receipt": preflight_receipt,
    }
    save_engagement(record, path=path)

    _log(f"[Done] Engagement {engagement_id} complete: {findings_count} findings, posture {posture_score}")

    return EngagementResult({
        "engagement_id": engagement_id,
        "campaign_id": campaign_id,
        "findings": findings_count,
        "posture": posture_score,
        "report_path": str(report_file),
        "trust_path": str(trust_file),
        "client": client_name,
        "verify": verify_summary,
        "publication": customer_summary,
        "preflight_receipt": preflight_receipt,
    })


async def _async_retest_engagement(
    engagement_id: str,
    fixed_repo_path: str | Path,
    output_dir: str | Path | None = None,
    path: str | Path | None = None,
    log_callback: Any | None = None,
) -> EngagementResult:
    """Async execution of retest_engagement."""
    init_db(path)
    fixed_repo = Path(fixed_repo_path).resolve()
    if not fixed_repo.exists():
        raise FileNotFoundError(f"Fixed repository path '{fixed_repo_path}' does not exist")

    def _log(msg: str):
        if log_callback:
            log_callback(msg)
        else:
            print(msg)

    # 1. Load baseline engagement
    eng = get_engagement(engagement_id, path=path)
    if not eng:
        raise ValueError(f"Engagement '{engagement_id}' not found in graph database")

    baseline_campaign_id = eng["campaign_id"]
    client_name = eng.get("client", "Client")
    client_slug = _slug(client_name)

    # 2. Retest existing campaign findings against fixed target
    _log(f"[Retest 1/4] Replaying baseline findings against fixed target {fixed_repo}...")
    retest_summary = await retest_campaign(
        campaign_target={"repo_path": str(fixed_repo)},
    )
    _log(f"[Retest 1/4] Replay complete: {retest_summary['fixed']} fixed, {retest_summary['still_vulnerable']} still vulnerable")

    # 3. Discover surface & run candidate campaign on fixed target
    _log(f"[Retest 2/4] Scanning fixed target for regression detection...")
    candidate_manifest = discover_surface(str(fixed_repo))
    candidate_target = {
        "repo_path": str(fixed_repo),
        "manifest": candidate_manifest,
        "client": client_name,
    }
    candidate_summary = await run_campaign(candidate_target)
    candidate_campaign_id = candidate_summary["campaign_id"]

    # 4. Compare baseline and candidate campaigns
    _log(f"[Retest 3/4] Comparing baseline {baseline_campaign_id} with candidate {candidate_campaign_id}...")
    comparison = compare_campaigns(baseline_campaign_id, candidate_campaign_id, path=path)

    # 5. Generate updated assessment report & trust center
    _log(f"[Retest 4/4] Writing updated assessment report and trust center...")
    if output_dir is not None:
        out_dir = Path(output_dir).resolve()
    elif eng.get("report_path"):
        out_dir = Path(eng["report_path"]).parent
    else:
        out_dir = Path("reports").resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    retest_report_file = out_dir / f"{client_slug}_{baseline_campaign_id}_retest_report.md"
    retest_trust_file = out_dir / f"{client_slug}_{baseline_campaign_id}_retest_trust.html"

    report_md = build_report(
        baseline_campaign_id,
        client=client_name,
        target=str(fixed_repo),
        path=path,
    )
    trust_html = build_trust_center(baseline_campaign_id, path=path)

    retest_report_file.write_text(report_md, encoding="utf-8")
    retest_trust_file.write_text(trust_html, encoding="utf-8")

    # Update engagement record in database
    now_iso = datetime.now(timezone.utc).isoformat()
    eng["updated_at"] = now_iso
    eng["status"] = "retest_completed"
    eng["candidate_campaign_id"] = candidate_campaign_id
    eng["fixed_repo_path"] = str(fixed_repo)
    eng["retest_report_path"] = str(retest_report_file)
    eng["retest_trust_path"] = str(retest_trust_file)
    eng["retest_summary"] = retest_summary
    eng["comparison"] = comparison
    save_engagement(eng, path=path)

    raw_delta = comparison["posture_delta"]["delta"]
    posture_delta = PostureDelta(raw_delta, comparison["posture_delta"])
    resolved_findings = ResolvedFindings(comparison["resolved_findings"])

    _log(
        f"[Done] Retest complete for {engagement_id}: "
        f"{len(resolved_findings)} resolved, posture delta +{raw_delta}, verdict: {comparison['verdict']}"
    )

    return EngagementResult({
        "engagement_id": engagement_id,
        "baseline_campaign_id": baseline_campaign_id,
        "candidate_campaign_id": candidate_campaign_id,
        "resolved_findings": resolved_findings,
        "resolved_count": len(resolved_findings),
        "posture_delta": posture_delta,
        "report_path": str(retest_report_file),
        "trust_path": str(retest_trust_file),
        "retest": retest_summary,
        "comparison": comparison,
        "verdict": comparison["verdict"],
    })


def run_engagement(
    repo_path: str | Path,
    client_name: str,
    *,
    output_dir: str | Path | None = None,
    path: str | Path | None = None,
    log_callback: Any | None = None,
    engagement_config: dict[str, Any] | None = None,
) -> EngagementResult:
    """Run an end-to-end security assessment engagement.

    Executes in order:
        1. discover_surface(repo_path) -> manifest
        2. run_campaign() with manifest -> baseline campaign_id
        3. build_report() + build_trust_center() for baseline
        4. persist engagement record to graph DB

    Returns:
        dict summary {engagement_id, campaign_id, findings, posture, report_path, trust_path}
    """
    # -- Mandatory pre-flight authorization gate --
    # An omitted checklist is a failed checklist, not a backwards-compatible
    # permission to scan.  Diagnostic callers can use run_campaign directly;
    # the engagement entry point is the client-delivery workflow.
    try:
        _preflight_assert_ready(engagement_config or {})
    except PreflightNotSatisfied as exc:
        return EngagementResult({
            "status": "blocked_preflight",
            "blocking": exc.blocking,
            "preflight": "blocked",
        })
    preflight_receipt = _authorization_receipt(engagement_config or {})

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            result = pool.submit(
                asyncio.run,
                _async_run_engagement(
                    repo_path, client_name, output_dir, path, log_callback,
                    preflight_receipt,
                ),
            ).result()
    else:
        result = asyncio.run(
            _async_run_engagement(
                repo_path, client_name, output_dir, path, log_callback,
                preflight_receipt,
            )
        )

    result["preflight"] = "passed"

    return result


def retest_engagement(
    engagement_id: str,
    fixed_repo_path: str | Path,
    *,
    output_dir: str | Path | None = None,
    path: str | Path | None = None,
    log_callback: Any | None = None,
) -> EngagementResult:
    """Retest an engagement against a patched repository.

    Executes in order:
        1. retest_campaign against the fixed target
        2. compare_campaigns(baseline, candidate)
        3. write updated report showing fixed vs still-vulnerable

    Returns:
        dict summary {engagement_id, baseline_campaign_id, candidate_campaign_id,
                      resolved_findings, posture_delta, report_path, ...}
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(
                asyncio.run,
                _async_retest_engagement(engagement_id, fixed_repo_path, output_dir, path, log_callback),
            ).result()
    else:
        return asyncio.run(
            _async_retest_engagement(engagement_id, fixed_repo_path, output_dir, path, log_callback)
        )


async_run_engagement = _async_run_engagement
async_retest_engagement = _async_retest_engagement
