"""Continuous security regression detection for Epimetheus Red."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

try:
    from app.graph.store import get_connection, get_finding, init_db
    from app.retest.executor import _key
    from app.schema.models import Finding
except ImportError:
    from graph.store import get_connection, get_finding, init_db
    from retest.executor import _key
    from schema.models import Finding

# Severity weights for posture score calculation.
# MUST match SEV_WEIGHT in app/web/app.js:
# const SEV_WEIGHT = { critical: 15, high: 8, medium: 3, low: 1, info: 0 };
SEVERITY_WEIGHTS: dict[str, int] = {
    "critical": 15,
    "high": 8,
    "medium": 3,
    "low": 1,
    "info": 0,
}

SEVERITY_RANK: dict[str, int] = {
    "info": 0,
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}


def load_campaign_findings(
    campaign_id: str,
    path: str | Path | None = None,
) -> list[Finding]:
    """Retrieve all findings belonging to a campaign from the graph store.

    Searches:
    1. Nodes tagged with this campaign_id (e.g. node-comp-<id>, campaign_id,
       or nodes with attributes.campaign_id == campaign_id).
    2. finding_nodes links to those nodes or directly to the campaign_id.
    3. Findings with context.campaign_id == campaign_id.

    Raises:
        ValueError: If campaign does not exist in graph store.
    """
    init_db(path)
    matched_node_ids: set[str] = set()
    finding_ids: set[str] = set()

    with get_connection(path) as conn:
        # 1. Match campaign nodes
        cur = conn.execute(
            """
            SELECT node_id, json_blob FROM nodes
            WHERE node_id = ?
               OR node_id = ?
               OR json_blob LIKE ?
            """,
            (campaign_id, f"node-comp-{campaign_id}", f"%{campaign_id}%"),
        )
        for row in cur.fetchall():
            nid = row["node_id"]
            if nid == campaign_id or nid == f"node-comp-{campaign_id}":
                matched_node_ids.add(nid)
            else:
                try:
                    blob = json.loads(row["json_blob"])
                    attrs = blob.get("attributes", {})
                    if attrs.get("campaign_id") == campaign_id:
                        matched_node_ids.add(nid)
                except Exception:
                    pass

        # 2. Finding IDs linked to matched nodes
        if matched_node_ids:
            placeholders = ",".join("?" * len(matched_node_ids))
            cur = conn.execute(
                f"SELECT DISTINCT finding_id FROM finding_nodes WHERE node_id IN ({placeholders})",
                list(matched_node_ids),
            )
            for r in cur.fetchall():
                finding_ids.add(r[0])

        # Also search finding_nodes directly by campaign_id or comp node
        cur = conn.execute(
            """
            SELECT DISTINCT finding_id FROM finding_nodes
            WHERE node_id = ? OR node_id = ?
            """,
            (campaign_id, f"node-comp-{campaign_id}"),
        )
        for r in cur.fetchall():
            finding_ids.add(r[0])

        # 3. Check findings table for context.campaign_id
        cur = conn.execute(
            "SELECT finding_id, json_blob FROM findings WHERE json_blob LIKE ?",
            (f"%{campaign_id}%",),
        )
        for r in cur.fetchall():
            try:
                fb = json.loads(r["json_blob"])
                ctx = fb.get("context", {})
                if ctx.get("campaign_id") == campaign_id:
                    finding_ids.add(r["finding_id"])
            except Exception:
                pass

    if not matched_node_ids and not finding_ids:
        raise ValueError(f"Campaign '{campaign_id}' not found")

    findings: list[Finding] = []
    for fid in sorted(finding_ids):
        f = get_finding(fid, path=path)
        if f is not None:
            findings.append(f)

    return findings


def compute_posture_score(findings: list[Finding]) -> int:
    """Compute weighted posture score (0-100) matching app/web/app.js computePosture."""
    penalty = 0
    for f in findings:
        sev = f.severity.value if hasattr(f.severity, "value") else str(f.severity).lower()
        penalty += SEVERITY_WEIGHTS.get(sev, 0)
    return max(0, 100 - penalty)


def compare_campaigns(
    baseline_campaign_id: str,
    candidate_campaign_id: str,
    path: str | Path | None = None,
) -> dict[str, Any]:
    """Compare two campaigns and report regressions.

    Returns:
        Structured diff dictionary with baseline, candidate, new_findings,
        resolved_findings, persisted_findings, severity_regressions,
        posture_delta, and verdict.
    """
    baseline_findings = load_campaign_findings(baseline_campaign_id, path=path)
    candidate_findings = load_campaign_findings(candidate_campaign_id, path=path)

    baseline_by_key: dict[str, Finding] = {}
    for f in baseline_findings:
        baseline_by_key[_key(f)] = f

    candidate_by_key: dict[str, Finding] = {}
    for f in candidate_findings:
        candidate_by_key[_key(f)] = f

    baseline_keys = set(baseline_by_key.keys())
    candidate_keys = set(candidate_by_key.keys())

    # new_findings: in candidate, not baseline (candidate finding IDs)
    new_findings = sorted([
        f.finding_id
        for f in candidate_findings
        if _key(f) not in baseline_keys
    ])

    # resolved_findings: in baseline, not candidate (baseline finding IDs)
    resolved_findings = sorted([
        f.finding_id
        for f in baseline_findings
        if _key(f) not in candidate_keys
    ])

    # persisted_findings: in both (same _key identity) (candidate finding IDs)
    persisted_findings = sorted([
        f.finding_id
        for f in candidate_findings
        if _key(f) in baseline_keys
    ])

    # severity_regressions: same finding, severity worsened
    severity_regressions: list[dict[str, str]] = []
    has_severity_improvement = False
    for key in sorted(candidate_keys & baseline_keys):
        base_f = baseline_by_key[key]
        cand_f = candidate_by_key[key]
        base_sev = (base_f.severity.value if hasattr(base_f.severity, "value") else str(base_f.severity)).lower()
        cand_sev = (cand_f.severity.value if hasattr(cand_f.severity, "value") else str(cand_f.severity)).lower()

        base_rank = SEVERITY_RANK.get(base_sev, 0)
        cand_rank = SEVERITY_RANK.get(cand_sev, 0)

        if cand_rank > base_rank:
            severity_regressions.append({
                "finding_key": key,
                "from": base_sev,
                "to": cand_sev,
            })
        elif cand_rank < base_rank:
            has_severity_improvement = True

    baseline_score = compute_posture_score(baseline_findings)
    candidate_score = compute_posture_score(candidate_findings)
    delta = candidate_score - baseline_score

    # Check for new critical or high findings
    has_new_crit_or_high = any(
        (f.severity.value if hasattr(f.severity, "value") else str(f.severity).lower()) in ("critical", "high")
        for f in candidate_findings
        if _key(f) not in baseline_keys
    )

    # Verdict determination:
    # "regressed" if any new critical/high OR any severity_regression OR candidate posture score meaningfully worse than baseline
    if has_new_crit_or_high or len(severity_regressions) > 0 or candidate_score < baseline_score:
        verdict = "regressed"
    elif candidate_score > baseline_score or len(resolved_findings) > 0 or has_severity_improvement:
        verdict = "improved"
    else:
        verdict = "unchanged"

    return {
        "baseline": baseline_campaign_id,
        "candidate": candidate_campaign_id,
        "new_findings": new_findings,
        "resolved_findings": resolved_findings,
        "persisted_findings": persisted_findings,
        "severity_regressions": severity_regressions,
        "posture_delta": {
            "baseline_score": baseline_score,
            "candidate_score": candidate_score,
            "delta": delta,
        },
        "verdict": verdict,
    }
