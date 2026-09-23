"""Assessment report generator for Epimetheus Red campaigns.

Produces client-ready security assessment reports in Markdown and printable HTML.
Extracts campaign findings and metadata from the graph store and renders:
- Header (Client, Target, Date, Scope, Campaign ID)
- Executive Summary (posture counts by severity + engine)
- Findings Table
- Critical Findings Deep-Dive (title, description, reproduction/evidence, remediation)
- Remediation Priorities (risk-ranked action plan)
- Fix Verification / Retest Section (lifecycle tracking by Finding.status)
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

try:
    from app.graph.store import get_connection, get_finding
    from app.report.html import render_html
    from app.schema.models import Finding, Severity
except ImportError:
    from graph.store import get_connection, get_finding
    from report.html import render_html
    from schema.models import Finding, Severity

# Canonical severity ordering for deterministic sorting
SEVERITY_ORDER: dict[Severity, int] = {
    Severity.CRITICAL: 0,
    Severity.HIGH: 1,
    Severity.MEDIUM: 2,
    Severity.LOW: 3,
    Severity.INFO: 4,
}


def _get_remediation(finding: Finding) -> str:
    """Extract remediation guidance from finding attributes, context, or evidence."""
    if hasattr(finding, "remediation") and getattr(finding, "remediation"):
        return str(getattr(finding, "remediation")).strip()
    if isinstance(finding.context, dict) and finding.context.get("remediation"):
        return str(finding.context["remediation"]).strip()
    for ev in finding.evidence:
        if isinstance(ev.payload, dict) and ev.payload.get("remediation"):
            return str(ev.payload["remediation"]).strip()
    return "Apply standard defense-in-depth mitigations, input validation, and least-privilege controls."


def load_campaign_findings(
    campaign_id: str,
    path: str | Path | None = None,
) -> tuple[dict[str, Any], list[Finding]]:
    """Load campaign target metadata and linked findings from the SQLite graph store.

    Returns:
        tuple of (metadata_dict, list_of_findings)
    Raises:
        ValueError if no campaign or linked findings exist.
    """
    metadata: dict[str, Any] = {
        "campaign_id": campaign_id,
        "client": None,
        "target": None,
        "date": None,
        "scope": None,
    }

    matched_node_ids: set[str] = set()

    with get_connection(path) as conn:
        # 1. Search for matching campaign nodes
        cur = conn.execute(
            """
            SELECT node_id, kind, label, json_blob FROM nodes
            WHERE node_id = ?
               OR node_id = ?
               OR json_blob LIKE ?
            """,
            (campaign_id, f"node-comp-{campaign_id}", f"%{campaign_id}%"),
        )
        for row in cur.fetchall():
            matched_node_ids.add(row["node_id"])
            try:
                blob = json.loads(row["json_blob"])
                attrs = blob.get("attributes", {})
                if attrs.get("campaign_id") == campaign_id or campaign_id in row["node_id"]:
                    tgt = attrs.get("target")
                    if isinstance(tgt, dict):
                        metadata["client"] = tgt.get("client") or tgt.get("client_name") or metadata["client"]
                        metadata["target"] = (
                            tgt.get("target")
                            or tgt.get("repo_path")
                            or tgt.get("endpoint")
                            or metadata["target"]
                        )
                        metadata["scope"] = tgt.get("scope") or metadata["scope"]
                        metadata["date"] = tgt.get("date") or metadata["date"]
                    elif isinstance(tgt, str):
                        metadata["target"] = tgt
                    if not metadata["target"] and row["label"]:
                        metadata["target"] = row["label"]
            except Exception:
                pass

        # 2. Collect finding IDs linked to matched nodes
        finding_ids: set[str] = set()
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
            WHERE node_id = ? OR node_id = ? OR node_id LIKE ?
            """,
            (campaign_id, f"node-comp-{campaign_id}", f"%{campaign_id}%"),
        )
        for r in cur.fetchall():
            finding_ids.add(r[0])

        # Also check findings table for context.campaign_id or matching JSON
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

    return metadata, findings


def build_report(
    campaign_id: str,
    *,
    client: str | None = None,
    target: str | None = None,
    scope: str | None = None,
    date: str | None = None,
    path: str | Path | None = None,
) -> str:
    """Generate a deterministic Markdown assessment report for a campaign.

    Args:
        campaign_id: Identifier of the campaign.
        client: Optional client override for report header.
        target: Optional target override for report header.
        scope: Optional scope override for report header.
        date: Optional date override for report header.
        path: Optional SQLite database path.

    Returns:
        Full markdown report as a string.
    """
    metadata, raw_findings = load_campaign_findings(campaign_id, path=path)

    # Deterministic sorting: severity rank first, then finding_id
    findings = sorted(
        raw_findings,
        key=lambda f: (SEVERITY_ORDER.get(f.severity, 99), f.finding_id),
    )

    # Calculate posture counts by severity
    severity_counts: dict[str, int] = {
        Severity.CRITICAL.value: 0,
        Severity.HIGH.value: 0,
        Severity.MEDIUM.value: 0,
        Severity.LOW.value: 0,
        Severity.INFO.value: 0,
    }
    for f in findings:
        sev_key = f.severity.value if hasattr(f.severity, "value") else str(f.severity).lower()
        severity_counts[sev_key] = severity_counts.get(sev_key, 0) + 1

    # Calculate counts by engine
    engine_counts: dict[str, int] = {}
    for f in findings:
        eng_key = f.engine.value if hasattr(f.engine, "value") else str(f.engine).lower()
        engine_counts[eng_key] = engine_counts.get(eng_key, 0) + 1

    # Calculate counts by status
    status_counts: dict[str, int] = {
        "open": 0,
        "fixed": 0,
        "reproduced": 0,
        "rejected": 0,
        "false_positive": 0,
    }
    for f in findings:
        st_key = f.status.value if hasattr(f.status, "value") else str(f.status).lower()
        status_counts[st_key] = status_counts.get(st_key, 0) + 1

    # Header parameters resolution
    report_client = client or metadata.get("client") or "Confidential Client"
    report_target = target or metadata.get("target") or "Target System"
    if date:
        report_date = date
    elif metadata.get("date"):
        report_date = str(metadata["date"])
    elif findings:
        earliest_dt = min(f.first_seen for f in findings)
        report_date = earliest_dt.strftime("%Y-%m-%d")
    else:
        report_date = "2026-09-23"

    if scope:
        report_scope = scope
    elif metadata.get("scope"):
        report_scope = str(metadata["scope"])
    elif engine_counts:
        engine_list = ", ".join(sorted(engine_counts.keys()))
        report_scope = f"Automated Security Evaluation ({engine_list})"
    else:
        report_scope = "Automated Security Evaluation"

    md_lines: list[str] = []

    # 1. Header
    md_lines.append("# Security Assessment Report")
    md_lines.append("")
    md_lines.append(f"- **Client:** {report_client}")
    md_lines.append(f"- **Target:** {report_target}")
    md_lines.append(f"- **Date:** {report_date}")
    md_lines.append(f"- **Scope:** {report_scope}")
    md_lines.append(f"- **Campaign ID:** `{campaign_id}`")
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")

    # 2. Executive Summary
    md_lines.append("## Executive Summary")
    md_lines.append("")
    md_lines.append(
        f"This security assessment report summarizes findings identified during automated campaign `{campaign_id}`."
    )
    md_lines.append("")
    md_lines.append("### Posture Overview")
    md_lines.append("")
    md_lines.append(f"- **Total Findings:** {len(findings)}")
    md_lines.append(f"- **Critical Severity:** {severity_counts['critical']}")
    md_lines.append(f"- **High Severity:** {severity_counts['high']}")
    md_lines.append(f"- **Medium Severity:** {severity_counts['medium']}")
    md_lines.append(f"- **Low Severity:** {severity_counts['low']}")
    md_lines.append(f"- **Informational:** {severity_counts['info']}")
    md_lines.append("")
    md_lines.append("### Severity Breakdown")
    md_lines.append("")
    md_lines.append("| Severity | Finding Count |")
    md_lines.append("| :--- | :--- |")
    md_lines.append(f"| Critical | {severity_counts['critical']} |")
    md_lines.append(f"| High | {severity_counts['high']} |")
    md_lines.append(f"| Medium | {severity_counts['medium']} |")
    md_lines.append(f"| Low | {severity_counts['low']} |")
    md_lines.append(f"| Info | {severity_counts['info']} |")
    md_lines.append(f"| **Total** | **{len(findings)}** |")
    md_lines.append("")
    md_lines.append("### Engine Breakdown")
    md_lines.append("")
    md_lines.append("| Engine | Finding Count |")
    md_lines.append("| :--- | :--- |")
    if engine_counts:
        for eng_name in sorted(engine_counts.keys()):
            md_lines.append(f"| {eng_name.capitalize()} | {engine_counts[eng_name]} |")
    else:
        md_lines.append("| None | 0 |")
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")

    # 3. Findings Table
    md_lines.append("## Findings Table")
    md_lines.append("")
    if findings:
        md_lines.append("| ID | Title | Severity | Engine | Status | Affected |")
        md_lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
        for f in findings:
            affected_str = ", ".join(f.affected) if f.affected else "N/A"
            sev_str = f.severity.value.upper() if hasattr(f.severity, "value") else str(f.severity).upper()
            eng_str = f.engine.value if hasattr(f.engine, "value") else str(f.engine)
            st_str = f.status.value if hasattr(f.status, "value") else str(f.status)
            md_lines.append(
                f"| `{f.finding_id}` | {f.title} | {sev_str} | {eng_str} | {st_str} | {affected_str} |"
            )
    else:
        md_lines.append("No security findings were identified during this campaign.")
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")

    # 4. Critical Findings Deep-Dive
    md_lines.append("## Critical Findings Deep-Dive")
    md_lines.append("")
    critical_findings = [f for f in findings if f.severity == Severity.CRITICAL]
    if critical_findings:
        for f in critical_findings:
            sev_str = f.severity.value.upper() if hasattr(f.severity, "value") else str(f.severity).upper()
            eng_str = f.engine.value if hasattr(f.engine, "value") else str(f.engine)
            st_str = f.status.value if hasattr(f.status, "value") else str(f.status)
            affected_str = ", ".join(f.affected) if f.affected else "N/A"
            remediation_text = _get_remediation(f)

            md_lines.append(f"### {sev_str}: {f.title} ({f.finding_id})")
            md_lines.append("")
            md_lines.append(f"- **Finding ID:** `{f.finding_id}`")
            md_lines.append(f"- **Engine:** `{eng_str}`")
            md_lines.append(f"- **Severity:** `{sev_str}`")
            md_lines.append(f"- **Status:** `{st_str}`")
            md_lines.append(f"- **Affected:** `{affected_str}`")
            md_lines.append("")
            md_lines.append("#### Description")
            md_lines.append(f"{f.description}")
            md_lines.append("")
            md_lines.append("#### Reproduction & Evidence")
            if f.evidence:
                sorted_ev = sorted(f.evidence, key=lambda e: e.evidence_id)
                for ev in sorted_ev:
                    ev_eng = ev.engine.value if hasattr(ev.engine, "value") else str(ev.engine)
                    verified_str = "Verified" if ev.verified else "Unverified"
                    md_lines.append(
                        f"- **Evidence `{ev.evidence_id}`** (Kind: `{ev.kind}`, Engine: `{ev_eng}`, Integrity: {verified_str})"
                    )
                    if ev.hash:
                        md_lines.append(f"  - **Hash:** `{ev.hash}`")
                    if ev.payload:
                        payload_json = json.dumps(ev.payload, indent=2, sort_keys=True)
                        md_lines.append("  - **Payload / Reproduction Artifact:**")
                        md_lines.append("```json")
                        md_lines.append(payload_json)
                        md_lines.append("```")
            else:
                md_lines.append("No explicit raw evidence artifacts attached to this finding.")
            if f.context:
                ctx_json = json.dumps(f.context, indent=2, sort_keys=True)
                md_lines.append("")
                md_lines.append("#### Context")
                md_lines.append("```json")
                md_lines.append(ctx_json)
                md_lines.append("```")
            md_lines.append("")
            md_lines.append("#### Remediation")
            md_lines.append(f"{remediation_text}")
            md_lines.append("")
    else:
        md_lines.append("No critical severity findings were identified during this assessment.")
        md_lines.append("")
    md_lines.append("---")
    md_lines.append("")

    # 5. Remediation Priorities
    md_lines.append("## Remediation Priorities")
    md_lines.append("")
    if findings:
        md_lines.append("Recommended remediation sequence prioritized by risk severity and exploitability:")
        md_lines.append("")
        for idx, f in enumerate(findings, start=1):
            sev_str = f.severity.value.upper() if hasattr(f.severity, "value") else str(f.severity).upper()
            affected_str = ", ".join(f.affected) if f.affected else "N/A"
            remediation_text = _get_remediation(f)
            md_lines.append(f"{idx}. **[{sev_str}] {f.title}** (`{f.finding_id}`)")
            md_lines.append(f"   - **Affected:** `{affected_str}`")
            md_lines.append(f"   - **Action:** {remediation_text}")
    else:
        md_lines.append("No remediation actions required.")
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")

    # 6. Fix Verification / Retest Section
    md_lines.append("## Fix Verification & Retest")
    md_lines.append("")
    md_lines.append("Status tracking for vulnerability remediation and verification across findings.")
    md_lines.append("")
    md_lines.append("### Status Summary")
    md_lines.append(f"- **Open (Pending Retest):** {status_counts['open']}")
    md_lines.append(f"- **Fixed / Verified:** {status_counts['fixed']}")
    md_lines.append(f"- **Reproduced:** {status_counts['reproduced']}")
    md_lines.append(f"- **Rejected:** {status_counts['rejected']}")
    md_lines.append(f"- **False Positive:** {status_counts['false_positive']}")
    md_lines.append("")
    md_lines.append("### Retest Verification Table")
    md_lines.append("")
    if findings:
        md_lines.append("| Finding ID | Title | Severity | Status | Verification Notes |")
        md_lines.append("| :--- | :--- | :--- | :--- | :--- |")
        status_notes = {
            "fixed": "Remediation verified; issue confirmed resolved in retest.",
            "open": "Remediation pending; requires fix deployment and retest.",
            "reproduced": "Vulnerability reproduced; awaiting remediation.",
            "rejected": "Remediation rejected by assessment engineering.",
            "false_positive": "Reviewed and verified as false positive.",
        }
        for f in findings:
            sev_str = f.severity.value.upper() if hasattr(f.severity, "value") else str(f.severity).upper()
            st_val = f.status.value if hasattr(f.status, "value") else str(f.status).lower()
            note = status_notes.get(st_val, f"Status: {st_val}")
            md_lines.append(
                f"| `{f.finding_id}` | {f.title} | {sev_str} | {st_val} | {note} |"
            )
    else:
        md_lines.append("No findings to verify.")
    md_lines.append("")

    return "\n".join(md_lines)


def build_html_report(
    campaign_id: str,
    *,
    client: str | None = None,
    target: str | None = None,
    scope: str | None = None,
    date: str | None = None,
    path: str | Path | None = None,
) -> str:
    """Generate a clean printable HTML assessment report for a campaign."""
    md = build_report(
        campaign_id,
        client=client,
        target=target,
        scope=scope,
        date=date,
        path=path,
    )
    title = f"Security Assessment Report - {campaign_id}"
    return render_html(md, title=title)
