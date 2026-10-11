"""Findings and campaign API routes for Epimetheus Red."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel

try:
    from app.security.auth import require_write_auth
    from app.campaign.runner import run_campaign
    from app.graph.store import (
        get_engagement,
        get_finding,
        get_finding_chain,
        list_campaigns,
        list_engagements,
        list_edges,
        list_findings,
        list_nodes,
        update_finding_status,
    )
    from app.report.generator import build_html_report, build_report
    from app.trust.center import build_trust_center
    from app.regression.detector import compare_campaigns
    from app.retest.executor import retest_campaign, retest_finding
    from app.schema.models import Edge, Finding, FindingStatus, SecurityNode
except ImportError:
    from security.auth import require_write_auth
    from campaign.runner import run_campaign
    from graph.store import (
        get_engagement,
        get_finding,
        get_finding_chain,
        list_campaigns,
        list_engagements,
        list_edges,
        list_findings,
        list_nodes,
        update_finding_status,
    )
    from report.generator import build_html_report, build_report
    from trust.center import build_trust_center
    from regression.detector import compare_campaigns
    from retest.executor import retest_campaign, retest_finding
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


@router.post("/campaigns", dependencies=[Depends(require_write_auth)])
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
    return summary


@router.post("/campaigns/compare", dependencies=[Depends(require_write_auth)])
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


@router.get("/findings", response_model=list[Finding])
def get_findings(
    severity: str | None = Query(None, description="Filter by severity"),
    engine: str | None = Query(None, description="Filter by engine"),
    status: str | None = Query(None, description="Filter by status"),
) -> list[Finding]:
    """List findings with optional filters."""
    return list_findings(severity=severity, engine=engine, status=status)


@router.get("/findings/{id}", response_model=Finding)
def get_finding_by_id(id: str) -> Finding:
    """Retrieve a single finding with evidence."""
    finding = get_finding(id)
    if finding is None:
        raise HTTPException(status_code=404, detail=f"Finding '{id}' not found")
    return finding


@router.get("/graph")
def get_graph() -> dict[str, list]:
    """Return the full security graph as nodes + edges JSON."""
    return {"nodes": [n.model_dump() for n in list_nodes()], "edges": [e.model_dump() for e in list_edges()]}


@router.get("/findings/{id}/chain", response_model=list[SecurityNode])
def get_finding_attack_chain(id: str) -> list[SecurityNode]:
    """Return the attack path (ordered nodes) for one finding."""
    if get_finding(id) is None:
        raise HTTPException(status_code=404, detail=f"Finding '{id}' not found")
    return get_finding_chain(id)


@router.post("/findings/{id}/status", response_model=Finding, dependencies=[Depends(require_write_auth)])
def post_finding_status(id: str, req: StatusUpdateRequest) -> Finding:
    """Update finding status (retest hook)."""
    try:
        status_enum = FindingStatus(req.status.lower())
    except ValueError:
        valid = [s.value for s in FindingStatus]
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status '{req.status}'. Must be one of: {valid}",
        )
    updated = update_finding_status(id, status_enum)
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Finding '{id}' not found")
    return updated


@router.post("/findings/{id}/retest", dependencies=[Depends(require_write_auth)])
async def post_finding_retest(id: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    """Replay a single finding through its engine to verify whether a fix works.

    Returns outcome: fixed | still_vulnerable | unavailable, and updates status.
    """
    target = (body or {}).get("target") if isinstance(body, dict) else None
    try:
        return await retest_finding(id, target if isinstance(target, dict) else None)
    except ValueError as err:
        raise HTTPException(status_code=404, detail=str(err))


@router.post("/campaigns/retest", dependencies=[Depends(require_write_auth)])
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
        if "text/html" in accept:
            content = build_html_report(id)
            return Response(content=content, media_type="text/html")
        else:
            content = build_report(id)
            return Response(content=content, media_type="text/markdown")
    except ValueError as err:
        raise HTTPException(status_code=404, detail=str(err))


@router.get("/campaigns/{id}/trust-center")
@router.post("/campaigns/{id}/trust-center")
def campaign_trust_center(id: str) -> Response:
    """Return the public Trust Center HTML page for a campaign."""
    try:
        content = build_trust_center(id)
        return Response(content=content, media_type="text/html")
    except ValueError as err:
        raise HTTPException(status_code=404, detail=str(err))
