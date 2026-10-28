"""Findings and campaign API routes for Epimetheus Red."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel

try:
    from app.campaign.runner import run_campaign
    from app.graph.store import (
        get_campaign_run,
        get_engagement,
        get_finding,
        get_finding_chain,
        customer_campaign_summary,
        list_customer_findings,
        load_campaign_snapshot,
        list_campaigns,
        list_engagements,
        list_edges,
        list_findings,
        list_nodes,
        update_finding_status,
    )
    from app.report.generator import (
        CampaignNotPublishable,
        build_html_report,
        build_report,
    )
    from app.trust.center import build_trust_center
    from app.regression.detector import compare_campaigns
    from app.retest.executor import retest_campaign, retest_finding
    from app.claims import assign_tier, customer_finding, is_shipped
    from app.schema.models import Edge, Finding, FindingStatus, SecurityNode
except ImportError:
    from campaign.runner import run_campaign
    from graph.store import (
        get_campaign_run,
        get_engagement,
        get_finding,
        get_finding_chain,
        customer_campaign_summary,
        list_customer_findings,
        load_campaign_snapshot,
        list_campaigns,
        list_engagements,
        list_edges,
        list_findings,
        list_nodes,
        update_finding_status,
    )
    from report.generator import (
        CampaignNotPublishable,
        build_html_report,
        build_report,
    )
    from trust.center import build_trust_center
    from regression.detector import compare_campaigns
    from retest.executor import retest_campaign, retest_finding
    from claims import assign_tier, customer_finding, is_shipped
    from schema.models import Edge, Finding, FindingStatus, SecurityNode

router = APIRouter()


class StatusUpdateRequest(BaseModel):
    status: str


class CampaignCompareRequest(BaseModel):
    model_config = {"extra": "ignore"}

    baseline: str = ""
    candidate: str = ""
    baseline_id: str | None = None
    candidate_id: str | None = None
    baseline_campaign_id: str | None = None
    candidate_campaign_id: str | None = None


@router.get("/campaigns")
def get_campaigns() -> list[dict[str, Any]]:
    """List available campaigns in the graph store."""
    return list_campaigns()


@router.post("/campaigns")
async def post_campaign(body: dict[str, Any]) -> dict[str, Any]:
    """Trigger a security campaign against a target and return the summary."""
    # Accept either a bare target object or an envelope like
    # {"name": ..., "target": {...}}. If a "target" sub-object is present,
    # use it regardless of how many sibling keys (name, etc.) accompany it.
    target = (
        body["target"]
        if ("target" in body and isinstance(body["target"], dict))
        else body
    )
    summary = await run_campaign(target)
    return customer_campaign_summary(summary["campaign_id"])


@router.post("/campaigns/compare")
def post_campaigns_compare(req: CampaignCompareRequest) -> dict[str, Any]:
    """Compare two campaigns and return regression detection diff."""
    baseline = req.baseline or req.baseline_id or req.baseline_campaign_id
    candidate = req.candidate or req.candidate_id or req.candidate_campaign_id
    if not baseline or not candidate:
        raise HTTPException(
            status_code=400,
            detail="Both 'baseline' and 'candidate' campaign IDs are required",
        )
    try:
        return compare_campaigns(baseline, candidate)
    except ValueError as err:
        raise HTTPException(status_code=404, detail=str(err))



@router.get("/engagements")
def get_engagements() -> list[dict[str, Any]]:
    """List stored engagement records, newest first."""
    return list_engagements()


@router.get("/engagements/{id}")
def get_engagement_by_id(id: str) -> dict[str, Any]:
    """Retrieve a single engagement record."""
    record = get_engagement(id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Engagement '{id}' not found")
    return record


def _customer_finding(id: str) -> Finding | None:
    finding = get_finding(id)
    if finding is None or not isinstance(finding.context.get("campaign_id"), str):
        return None
    try:
        rows = list_customer_findings(campaign_id=finding.context["campaign_id"])
    except ValueError:
        return None
    return next((row for row in rows if row.finding_id == id), None)


@router.get("/diagnostics/findings")
def get_diagnostic_findings(campaign_id: str | None = Query(None)) -> dict[str, Any]:
    """Explicit private diagnostics; not customer counts, clean posture or proof."""
    try:
        rows = load_campaign_snapshot(campaign_id)["findings"] if campaign_id is not None else list_findings()
    except ValueError as err:
        raise HTTPException(status_code=404, detail=str(err))
    for finding in rows:
        assign_tier(finding)
    return {"view": "private_diagnostic", "posture_score": None, "publishable": False,
            "findings": [finding.model_dump(mode="json") for finding in rows]}


@router.get("/findings", response_model=list[Finding])
def get_findings(
    severity: str | None = Query(None, description="Filter by severity"),
    engine: str | None = Query(None, description="Filter by engine"),
    status: str | None = Query(None, description="Filter by customer status"),
    campaign_id: str | None = Query(None, description="Exact campaign scope"),
) -> list[Finding]:
    """Only eligible customer findings in evidence-validated healthy runs."""
    try:
        return list_customer_findings(campaign_id=campaign_id, severity=severity, engine=engine, status=status)
    except ValueError as err:
        raise HTTPException(status_code=404, detail=str(err))


@router.get("/findings/{id}", response_model=Finding)
def get_finding_by_id(id: str) -> Finding:
    """Retrieve a single eligible customer finding with matched provenance."""
    finding = _customer_finding(id)
    if finding is None:
        raise HTTPException(status_code=404, detail=f"Finding '{id}' not found")
    return finding


@router.get("/graph")
def get_graph(campaign_id: str | None = Query(None)) -> dict[str, Any]:
    """Customer graph only; failed/candidate campaigns cannot lend attack paths."""
    try:
        campaigns = [load_campaign_snapshot(campaign_id)["assessment"]] if campaign_id is not None else list_campaigns()
        rows = list_customer_findings(campaign_id=campaign_id)
    except ValueError as err:
        raise HTTPException(status_code=404, detail=str(err))
    healthy = {campaign["campaign_id"] for campaign in campaigns if campaign["publishable"]}
    allowed: set[str] = set()
    for cid in healthy:
        allowed.update(load_campaign_snapshot(cid)["node_ids"])
    for finding in rows:
        allowed.update(node.node_id for node in get_finding_chain(finding.finding_id)
                       if node.attributes.get("campaign_id") in (None, finding.context["campaign_id"]))
    nodes = [node for node in list_nodes() if node.node_id in allowed and node.attributes.get("campaign_id") in healthy | {None}]
    node_ids = {node.node_id for node in nodes}
    edges = [edge for edge in list_edges() if edge.src in node_ids and edge.dst in node_ids]
    complete = bool(campaigns) and all(campaign["publishable"] for campaign in campaigns)
    return {"view": "customer", "publishable": complete, "degraded": not complete,
            "posture_score": campaigns[0]["posture_score"] if complete and len(campaigns) == 1 else None,
            "findings": len(rows), "nodes": [node.model_dump(mode="json") for node in nodes],
            "edges": [edge.model_dump(mode="json") for edge in edges]}


@router.get("/findings/{id}/chain", response_model=list[SecurityNode])
def get_finding_attack_chain(id: str) -> list[SecurityNode]:
    """Return the attack path (ordered nodes) for one finding."""
    finding = _customer_finding(id)
    if finding is None:
        raise HTTPException(status_code=404, detail=f"Finding '{id}' not found")
    return [node for node in get_finding_chain(id) if node.attributes.get("campaign_id") in (None, finding.context["campaign_id"])]


@router.post("/findings/{id}/status", response_model=Finding)
def post_finding_status(id: str, req: StatusUpdateRequest) -> Finding:
    """Update finding status (retest hook)."""
    try:
        status_enum = FindingStatus(req.status)
    except ValueError:
        valid = [s.value for s in FindingStatus]
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status '{req.status}'. Must be one of: {valid}",
        )
    if _customer_finding(id) is None:
        raise HTTPException(status_code=404, detail=f"Finding '{id}' not found")
    if status_enum in (FindingStatus.FIXED, FindingStatus.REPRODUCED):
        # "fixed" is a proof claim, not an editable field. Only a same-target
        # retest that replayed the exploit may set it.
        raise HTTPException(
            status_code=409,
            detail=(
                "'fixed' cannot be set directly. Verify the fix by replaying the "
                "finding: POST /findings/{id}/retest against the same target."
            ),
        )
    updated = update_finding_status(id, status_enum)
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Finding '{id}' not found")
    return customer_finding(updated)


@router.post("/findings/{id}/retest")
async def post_finding_retest(id: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    """Replay a single finding through its engine to verify whether a fix works.

    Returns outcome: fixed | still_vulnerable | unavailable, and updates status.
    """
    target = (body or {}).get("target") if isinstance(body, dict) else None
    try:
        return await retest_finding(id, target if isinstance(target, dict) else None)
    except ValueError as err:
        raise HTTPException(status_code=404, detail=str(err))


@router.post("/campaigns/retest")
async def post_campaign_retest(body: dict[str, Any] | None = None) -> dict[str, Any]:
    """Retest every live finding (optionally filtered by engine/status).

    Body (all optional): {"target": {...}, "engine": "...", "status": "..."}
    """
    body = body or {}
    target = body.get("target") if isinstance(body.get("target"), dict) else None
    return await retest_campaign(
        campaign_target=target,
        engine=body.get("engine"),
        status=body.get("status"),
    )


@router.get("/campaigns/{id}/report")
def get_campaign_report(id: str, request: Request) -> Response:
    """Return security assessment report for a campaign in HTML or Markdown.

    Returns HTML if Accept header contains text/html, otherwise Markdown.
    """
    accept = request.headers.get("accept", "")
    try:
        summary = get_campaign_run(id)
        if "text/html" in accept:
            content = build_html_report(
                id, campaign_summary=summary, require_attestation=True
            )
            return Response(content=content, media_type="text/html")
        content = build_report(id, campaign_summary=summary, require_attestation=True)
        return Response(content=content, media_type="text/markdown")
    except CampaignNotPublishable as err:
        raise HTTPException(status_code=409, detail=str(err))
    except ValueError as err:
        raise HTTPException(status_code=404, detail=str(err))


@router.get("/campaigns/{id}/trust-center")
@router.post("/campaigns/{id}/trust-center")
def campaign_trust_center(id: str) -> Response:
    """Return the public Trust Center HTML page for a campaign."""
    try:
        content = build_trust_center(id, require_attestation=True)
        return Response(content=content, media_type="text/html")
    except CampaignNotPublishable as err:
        raise HTTPException(status_code=409, detail=str(err))
    except ValueError as err:
        raise HTTPException(status_code=404, detail=str(err))


@router.get("/campaigns/{id}/summary")
def get_campaign_summary_route(id: str) -> dict[str, Any]:
    """Return the stored run attestation for a campaign.

    The single source of truth for counts, tiers and publishability; the report,
    the Trust Center, the dashboard and this endpoint all read the same record.
    """
    try:
        return customer_campaign_summary(id)
    except ValueError as err:
        raise HTTPException(status_code=404, detail=str(err))
