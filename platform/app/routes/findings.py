"""Findings and campaign API routes for Epimetheus Red."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

try:
    from app.campaign.runner import run_campaign
    from app.graph.store import get_finding, list_findings, update_finding_status
    from app.schema.models import Finding, FindingStatus
except ImportError:
    from campaign.runner import run_campaign
    from graph.store import get_finding, list_findings, update_finding_status
    from schema.models import Finding, FindingStatus

router = APIRouter()


class StatusUpdateRequest(BaseModel):
    status: str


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
    return summary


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


@router.post("/findings/{id}/status", response_model=Finding)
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
