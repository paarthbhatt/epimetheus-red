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
from collections import Counter
from pathlib import Path
from typing import Any

try:
    from app.claims import (
        SHIPPED_TIERS,
        TIER_CANDIDATE,
        TIER_CODE_REVIEW,
        TIER_DYNAMIC,
        TIER_LABELS,
        TIER_POSTURE,
        customer_finding,
        customer_status,
        retest_receipt,
        verification_receipt,
        split_findings,
        tier_counts,
        tier_of,
    )
    from app.graph.store import get_connection, load_campaign_snapshot
    from app.regression.detector import SEVERITY_WEIGHTS
    from app.report.html import render_report_html
    from app.schema.models import Engine, Finding, FindingStatus, Severity
except ImportError:
    from claims import (
        SHIPPED_TIERS,
        TIER_CANDIDATE,
        TIER_CODE_REVIEW,
        TIER_DYNAMIC,
        TIER_LABELS,
        TIER_POSTURE,
        customer_finding,
        customer_status,
        retest_receipt,
        verification_receipt,
        split_findings,
        tier_counts,
        tier_of,
    )
    from graph.store import get_connection, load_campaign_snapshot
    from regression.detector import SEVERITY_WEIGHTS
    from report.html import render_report_html
    from schema.models import Engine, Finding, FindingStatus, Severity

# Canonical 5 platform engines and their assessment roles
ENGINE_ROLES: dict[str, str] = {
    "guardiant": "static code scan",
    "entropy": "prompt-injection defense",
    "leviathan": "adversarial red-team",
    "atreides": "MCP authorization",
    "agentyc": "agent runtime replay",
}

ALL_ENGINES: list[str] = [
    "guardiant",
    "entropy",
    "leviathan",
    "atreides",
    "agentyc",
]

# Canonical severity ordering for deterministic sorting
SEVERITY_ORDER: dict[Severity, int] = {
    Severity.CRITICAL: 0,
    Severity.HIGH: 1,
    Severity.MEDIUM: 2,
    Severity.LOW: 3,
    Severity.INFO: 4,
}

REPO_ONLY_RETEST_NOTE = (
    "Retest: skipped — no live endpoint to replay against (repo-only target). "
    "Retest becomes available when a staging endpoint or stdio MCP command is provided."
)


class CampaignNotPublishable(RuntimeError):
    """A campaign is blocked from rendering/publishing a report.

    Raised by engagement/report flows when a campaign failed its publication
    gates (verification budget exhausted, unsafe execution mode, degraded
    boundary, etc.). Carries a short ``reason`` and human-readable ``details``;
    the CLI must print a "publication blocked" failure instead of COMPLETE.
    """

    def __init__(
        self,
        reason: str,
        details: list[str] | None = None,
        *,
        campaign_id: str | None = None,
    ) -> None:
        super().__init__(f"{reason}: {'; '.join(details)}" if details else reason)
        self.reason = reason
        self.details = list(details or [])
        self.campaign_id = campaign_id


def posture_breakdown(severity_counts: dict[str, int]) -> str:
    """Explain the weighted posture penalty when findings reduce the score."""
    penalty = sum(
        int(severity_counts.get(severity, 0)) * weight
        for severity, weight in SEVERITY_WEIGHTS.items()
    )
    if penalty <= 0:
        return ""

    terms = []
    for severity in ("critical", "high", "medium", "low", "info"):
        count = int(severity_counts.get(severity, 0))
        if count:
            contribution = count * SEVERITY_WEIGHTS.get(severity, 0)
            terms.append(f"{count} {severity} ({contribution})")
    score = max(0, 100 - penalty)
    return f"posture penalty: {' + '.join(terms)} = {penalty} -> score {score}"


def verification_info(finding: Finding) -> dict[str, Any] | None:
    """Verification annotation written by app/verify/verifier.py.

    Lives at context['verification'] = {status, confidence, backend, [model]}.
    Returns None when the finding was never verified.
    """
    ver = (finding.context or {}).get("verification") if isinstance(finding.context, dict) else None
    return ver if isinstance(ver, dict) else None


def _first_evidence_hash(finding: Finding) -> str:
    """First non-empty evidence hash (sha256), falling back to the
    hash-chained llm_verification record."""
    for ev in finding.evidence:
        if ev.hash:
            return str(ev.hash)
    for ev in finding.evidence:
        if ev.kind == "llm_verification" and ev.hash:
            return str(ev.hash)
    return ""


def hash_prefix(evidence_hash: str, length: int = 12) -> str:
    """12-char hex prefix of a sha256 evidence hash ('sha256:' prefix stripped)."""
    h = str(evidence_hash or "")
    if h.startswith("sha256:"):
        h = h[len("sha256:"):]
    hexpart = "".join(c for c in h if c in "0123456789abcdefABCDEF")
    return hexpart[:length] if hexpart else h[:length]


def taint_path_for(finding: Finding) -> list[str]:
    """Source->sink taint chain recorded by the taint engine, if any.

    Lives at evidence.payload['taint_path'] (kind='scan_output'). Returns []
    when no evidence carries a usable chain.
    """
    path = None
    for ev in finding.evidence:
        payload = ev.payload if isinstance(ev.payload, dict) else None
        if payload and isinstance(payload.get("taint_path"), list) and payload["taint_path"]:
            path = payload["taint_path"]
            break
    if not path:
        return []
    return [str(x) for x in path]


def repro_steps(finding: Finding) -> list[str]:
    """Reproduction guidance: source->sink steps when a taint path exists,
    otherwise generic verification steps anchored on affected file:line."""
    path = taint_path_for(finding)
    if path:
        steps = [
            f"Reproduce the taint path from source to sink ({len(path)} hops):",
        ]
        steps += [f"{i}. Review/trace `{hop}`" for i, hop in enumerate(path, 1)]
        steps.append(f"Confirm the sink in `{path[-1]}` is reachable from the source in `{path[0]}` without an effective sanitizer.")
        return steps
    affected = [a for a in finding.affected if a]
    steps = ["Verify this finding manually:"]
    if affected:
        steps.append(f"1. Inspect the affected component{'s' if len(affected) > 1 else ''}: {', '.join(f'`{a}`' for a in affected)}.")
    steps.append("2. Replay the engine evidence recorded for this finding (see evidence payloads and hashes).")
    steps.append("3. Confirm the vulnerable behavior is observable, then re-run this campaign to check the fix.")
    return steps


def fix_patches_for(
    finding: Finding,
    campaign_summary: dict[str, Any] | None,
) -> list[str]:
    """Guardiant fixPatches for this finding, taken from the campaign summary
    when it is passed through (accepts several shapes; [] when absent)."""
    if not isinstance(campaign_summary, dict):
        return []
    raw: Any = campaign_summary.get("fixPatches") or campaign_summary.get("fix_patches") or []
    patches: list[Any] = []
    if isinstance(raw, dict):
        key = f"{finding.engine.value if hasattr(finding.engine, 'value') else finding.engine}:{finding.finding_id}"
        for k in (finding.finding_id, key):
            if k in raw:
                v = raw[k]
                patches = v if isinstance(v, list) else [v]
                break
        else:
            patches = [v for v in raw.values() if isinstance(v, (str, dict))]
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict):
                if item.get("finding_id") in (finding.finding_id, finding.engine_finding_id) or not item.get("finding_id"):
                    patches.append(item)
            elif isinstance(item, str):
                patches.append(item)
    out: list[str] = []
    for p in patches:
        if isinstance(p, dict):
            text = p.get("patch") or p.get("diff") or p.get("suggestion") or json.dumps(p, sort_keys=True)
            out.append(str(text))
        else:
            out.append(str(p))
    return out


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
    """Use the canonical scoped/evidence-hydrating store reader."""
    snapshot = load_campaign_snapshot(campaign_id, path=path)
    return snapshot["metadata"], snapshot["findings"]


def load_attack_paths(campaign_id: str, path: str | Path | None = None) -> list[dict[str, Any]]:
    """Load the cross-engine causal attack paths persisted for a campaign.

    Reads the ``cross_engine_exploit`` edges (the moat edge kind) the correlation
    pass wrote, and joins each hop back to its node label for rendering.
    """
    chains: list[dict[str, Any]] = []
    with get_connection(path) as conn:
        edge_rows = conn.execute(
            "SELECT src, dst, json_blob FROM edges WHERE relation = ? ORDER BY src, dst",
            ("cross_engine_exploit",),
        ).fetchall()
        labels: dict[str, str] = {}
        for row in conn.execute("SELECT node_id, label FROM nodes").fetchall():
            labels[row["node_id"]] = row["label"]

    for row in edge_rows:
        try:
            attrs = json.loads(row["json_blob"]) if row["json_blob"] else {}
        except (TypeError, ValueError):
            attrs = {}
        if attrs.get("campaign_id") != campaign_id:
            continue
        node_path = attrs.get("path") or [row["src"], row["dst"]]
        chains.append({
            "chain_id": attrs.get("chain_id", ""),
            "engines": attrs.get("engines", []),
            "edge_kinds": attrs.get("edge_kinds", []),
            "narrative": attrs.get("narrative", ""),
            "finding_ids": attrs.get("finding_ids", []),
            "receipt_ids": attrs.get("receipt_ids", []),
            "receipt_ids_by_finding": attrs.get("receipt_ids_by_finding", {}),
            "path": [{"node_id": nid, "label": labels.get(nid, nid)} for nid in node_path],
        })
    # Widest chains (most engines) first, then stable.
    chains.sort(key=lambda c: (-len(c["engines"]), c["chain_id"]))
    return chains


def _report_context(
    campaign_id: str,
    *,
    client: str | None = None,
    target: str | None = None,
    scope: str | None = None,
    date: str | None = None,
    path: str | Path | None = None,
    campaign_summary: dict[str, Any] | None = None,
    require_attestation: bool = False,
) -> dict[str, Any]:
    """Load a campaign and resolve everything both report renderers need.

    Applies the publication gate: a campaign whose stored run record says it
    was degraded (verification skipped/failed, engine crashed, scanner fell
    back) raises CampaignNotPublishable instead of rendering.
    """
    snapshot = load_campaign_snapshot(campaign_id, path=path)
    metadata, raw_findings = snapshot["metadata"], snapshot["findings"]
    assessment = snapshot["assessment"]
    if not assessment["publishable"]:
        raise CampaignNotPublishable(
            "campaign is not publishable (degraded or incomplete run)",
            assessment["degraded_reasons"],
            campaign_id=campaign_id,
        )
    # Caller-supplied display/patch data cannot replace the persisted run gate.
    summary = {**(snapshot["summary"] or {}), **assessment}
    patches = dict(snapshot["patches"])
    supplied = (campaign_summary or {}).get("fixPatches")
    if isinstance(supplied, dict):
        patches.update({fid: values for fid, values in supplied.items() if isinstance(values, list) and all(isinstance(value, str) for value in values)})
    summary["fixPatches"] = patches

    # Partition by evidence tier. Posture metrics are not target vulnerabilities;
    # unverified static candidates are not findings at all. Only dynamically
    # verified and code-review-confirmed findings enter the counts.
    buckets = split_findings(raw_findings)
    posture_findings = sorted(buckets["posture"], key=lambda f: f.finding_id)
    candidates = sorted(
        buckets["candidates"],
        key=lambda f: (SEVERITY_ORDER.get(f.severity, 99), f.finding_id),
    )

    # Deterministic sorting: severity rank first, then finding_id
    findings = sorted(
        [customer_finding(f) for f in buckets["shipped"]],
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
    elif raw_findings:
        report_date = min(f.first_seen for f in raw_findings).strftime("%Y-%m-%d")
    else:
        report_date = "Not recorded"

    if scope:
        report_scope = scope
    elif metadata.get("scope"):
        report_scope = str(metadata["scope"])
    elif engine_counts:
        engine_list = ", ".join(sorted(engine_counts.keys()))
        report_scope = f"Automated Security Evaluation ({engine_list})"
    else:
        report_scope = "Automated Security Evaluation"

    return {
        "campaign_id": campaign_id,
        "findings": findings,
        "candidates": candidates,
        "posture_findings": posture_findings,
        "tier_counts": tier_counts(raw_findings),
        # Verification precision covers every non-posture finding: shipped and
        # not-yet-shipped alike. Hiding the needs-review/suspected counts would
        # make the verification layer look better than it is.
        "precision_stats": precision_stats([*findings, *candidates]),
        "severity_counts": dict(severity_counts),
        "active_severity_counts": dict(Counter(f.severity for f in findings if customer_status(f) != "fixed")),
        "engine_counts": engine_counts,
        "status_counts": status_counts,
        "client": report_client,
        "target": report_target,
        "date": report_date,
        "scope": report_scope,
        "campaign_summary": summary,
        "posture_score": assessment["posture_score"],
        "posture_status": assessment["posture_status"],
    }


def _set_diagnostic_view(ctx: dict[str, Any], include: bool, confirmed_only: bool) -> list[Finding]:
    detected = [*ctx["findings"], *ctx.get("candidates", []), *ctx.get("posture_findings", [])]
    ctx["candidates"] = list(ctx.get("candidates", [])) if include and not confirmed_only else []
    ctx["posture_findings"] = list(ctx.get("posture_findings", [])) if include else []
    ctx["include_diagnostics"] = include
    return detected


def precision_stats(findings: list[Finding]) -> dict[str, int]:
    """Count findings by AI-verification status (context['verification'])."""
    stats = {"confirmed": 0, "needs_review": 0, "suspected_fp": 0, "unverified": 0}
    for f in findings:
        ver = verification_info(f) if verification_receipt(f) is not None else None
        status = str(ver.get("status") or "") if ver else ""
        if status in stats:
            stats[status] += 1
        else:
            stats["unverified"] += 1
    return stats


class EmptyReportError(RuntimeError):
    """Raised when a report would render from an empty/zeroed campaign state.

    Publication gate 0: a report that would show '0 findings / posture 100'
    for a campaign that actually has findings (or a posture of 100 while the
    campaign summary carries critical/high findings) is a rendering failure,
    not a report. Refuse to render rather than ship a misleading artifact.
    """


def assert_renderable(
    findings: list[Finding],
    campaign_summary: dict[str, Any] | None = None,
    *,
    allow_empty: bool = False,
    detected: list[Finding] | None = None,
) -> None:
    """Gate 0 + 1: refuse to render a report from inconsistent or empty state.

    ``findings`` are the verified findings that ship. ``detected`` is everything
    the campaign detected (verified + unverified candidates): a clean run whose
    candidates were all rejected still produces a legitimate report ("no
    verified findings; N candidates not shipped"), while a campaign that
    detected nothing at all is a failure, not a report.

    allow_empty exists ONLY for internal diagnostics/tests that deliberately
    exercise the empty-state rendering path; publication paths must never
    set it.
    """
    detected = list(findings if detected is None else detected)
    if not detected:
        if allow_empty:
            return
        raise EmptyReportError(
            "report would render zero findings — refusing "
            "(gate 0: no empty render)"
        )
    if campaign_summary:
        # Gate 1: the rendered count must equal the verified count the run
        # recorded. Comparing against the raw total would count unverified
        # static candidates as shipped findings.
        tiers = campaign_summary.get("claim_tiers")
        if isinstance(tiers, dict):
            expected = int(tiers.get(TIER_DYNAMIC, 0)) + int(tiers.get(TIER_CODE_REVIEW, 0))
        else:
            expected = int(campaign_summary.get("findings", 0) or 0)
        if expected and len(findings) != expected:
            raise EmptyReportError(
                f"rendered findings ({len(findings)}) != recorded verified count "
                f"({expected}) — refusing (gate 1: bundle-vs-report)"
            )


def _attestation_lines(
    campaign_summary: dict[str, Any] | None,
) -> tuple[list[str], list[str]]:
    """(AI-mode attestation lines, extra posture lines) from the campaign summary."""
    lines: list[str] = []
    posture: list[str] = []
    if isinstance(campaign_summary, dict):
        mode = campaign_summary.get("guardiant_mode")
        if mode:
            lines.append(f"- **AI-mode attestation:** Guardiant ran in `{mode}` mode for this campaign.")
        verify = campaign_summary.get("verify")
        if isinstance(verify, dict) and verify.get("backend"):
            lines.append(f"- **AI verification backend:** `{verify['backend']}`.")
        elif isinstance(verify, dict) and verify.get("skipped"):
            # Honest skip: the verify stage never ran, so no verdicts exist.
            # Stamped loudly instead of letting '0 confirmed' read silently.
            lines.append(
                "- **AI verification:** verify stage skipped "
                f"({verify.get('reason', 'no backend configured')})."
            )
        posture_score = campaign_summary.get("posture_score")
        if posture_score is not None:
            posture.append(f"- **Posture score:** {posture_score}")
    return lines, posture


def build_report(
    campaign_id: str,
    *,
    client: str | None = None,
    target: str | None = None,
    scope: str | None = None,
    date: str | None = None,
    path: str | Path | None = None,
    campaign_summary: dict[str, Any] | None = None,
    confirmed_only: bool = False,
    include_diagnostics: bool = False,
    retest_note: str | None = None,
    require_attestation: bool = False,
) -> str:
    """Generate a deterministic Markdown assessment report for a campaign.

    Args:
        campaign_id: Identifier of the campaign.
        client: Optional client override for report header.
        target: Optional target override for report header.
        scope: Optional scope override for report header.
        date: Optional date override for report header.
        path: Optional SQLite database path.
        campaign_summary: Optional fix-patch display data; cannot override the
            persisted publication gate, counts, verifier or posture.
        confirmed_only: Compatibility flag; customer reports always exclude
            candidates and static posture rows.
        include_diagnostics: Explicit private diagnostic appendix, default False.
            Diagnostic rows never change customer totals, scores or fix counts.
        retest_note: Optional honest explanation for a retest that is not
            available, such as a repo-only target with no live endpoint. When
            omitted, the historical status summary is preserved.

    Returns:
        Full markdown report as a string.
    """
    ctx = _report_context(
        campaign_id,
        client=client,
        target=target,
        scope=scope,
        date=date,
        path=path,
        campaign_summary=campaign_summary,
        require_attestation=require_attestation,
    )
    diagnostic_rows = _set_diagnostic_view(ctx, include_diagnostics, confirmed_only)
    assert_renderable(ctx["findings"], ctx["campaign_summary"], detected=diagnostic_rows)
    campaign_summary = ctx.get("campaign_summary")
    findings: list[Finding] = ctx["findings"]
    candidates: list[Finding] = ctx.get("candidates", [])
    posture_findings: list[Finding] = ctx.get("posture_findings", [])
    severity_counts: dict[str, int] = ctx["severity_counts"]
    engine_counts: dict[str, int] = ctx["engine_counts"]
    status_counts: dict[str, int] = ctx["status_counts"]
    report_client = ctx["client"]
    report_target = ctx["target"]
    report_date = ctx["date"]
    report_scope = ctx["scope"]

    try:
        from app.report.brand import compute_posture as _compute_posture
    except ImportError:
        from report.brand import compute_posture as _compute_posture

    # Unverified candidates and suspected false positives are never presented as
    # shipped findings. confirmed_only mode drops the transparency appendix too.
    if confirmed_only:
        candidates = []

    md_lines: list[str] = []

    # 1. Header
    md_lines.append("# Security Assessment Report")
    md_lines.append("")
    md_lines.append(f"- **Client:** {report_client}")
    md_lines.append(f"- **Target:** {report_target}")
    md_lines.append(f"- **Date:** {report_date}")
    md_lines.append(f"- **Scope:** {report_scope}")
    md_lines.append(f"- **Campaign ID:** `{campaign_id}`")
    posture_score = ctx["posture_score"]
    posture_detail = posture_breakdown(ctx["active_severity_counts"]) if posture_score is not None else ""
    attestation, posture_extra = _attestation_lines(campaign_summary)
    if posture_extra:
        md_lines.extend(posture_extra)
    else:
        md_lines.append(f"- **Posture score:** {posture_score}" if posture_score is not None else "- **Posture score:** Unknown / not measured — no clean-posture claim")
    if posture_detail:
        md_lines.append(f"- **{posture_detail}**")
    pstats = ctx.get("precision_stats") or precision_stats(findings)
    md_lines.append(
        "- **Verification precision:** "
        f"{pstats['confirmed']} confirmed / {pstats['needs_review']} needs review / "
        f"{pstats['suspected_fp']} suspected false positive"
        + (f" / {pstats['unverified']} unverified" if pstats["unverified"] else "")
    )
    md_lines.extend(attestation)
    tiers = ctx.get("tier_counts", {})
    md_lines.append(
        "- **Evidence tiers:** "
        f"{tiers.get(TIER_DYNAMIC, 0)} dynamically verified (live target) / "
        f"{tiers.get(TIER_CODE_REVIEW, 0)} confirmed by code review / "
        f"{tiers.get(TIER_CANDIDATE, 0)} unverified candidates (not shipped) / "
        f"{tiers.get(TIER_POSTURE, 0)} control-posture metrics"
    )
    if campaign_summary is None:
        md_lines.append(
            "- **ATTESTATION MISSING:** this report was built without a campaign run "
            "record, so verification and coverage cannot be proven. Internal use "
            "only — do not deliver to a client."
        )
    md_lines.append(
        "- **Honesty note:** Accuracy is measured, not asserted — this platform's "
        "precision/recall is published on the Trust Center alongside methodology."
    )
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
    md_lines.append("### Engine Coverage")
    md_lines.append("")
    md_lines.append("| Engine | Role | Finding Count |")
    md_lines.append("| :--- | :--- | :--- |")
    for eng_key in ALL_ENGINES:
        role = ENGINE_ROLES.get(eng_key, "")
        count = engine_counts.get(eng_key, 0)
        count_display = str(count) if count > 0 else "not run / 0 findings"
        md_lines.append(f"| {eng_key.capitalize()} | {role} | {count_display} |")
    for eng_key in sorted(engine_counts.keys()):
        if eng_key not in ALL_ENGINES:
            count = engine_counts[eng_key]
            md_lines.append(f"| {eng_key.capitalize()} | custom engine | {count} |")
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")

    # 2a. Security Posture (non-vulnerability). Policy/posture metrics — e.g.
    # Entropy's firewall evaluation when no target model was reachable — describe
    # a control's configuration, NOT an observed target vulnerability. They are
    # reported here, deliberately separate from the findings above.
    if posture_findings:
        md_lines.append("## Security Posture (Non-Vulnerability)")
        md_lines.append("")
        md_lines.append(
            "These are control-posture metrics computed without contacting the target. "
            "They are **not** target vulnerabilities and are excluded from the finding "
            "counts and severity totals above."
        )
        md_lines.append("")
        md_lines.append("| Engine | Metric | Detail |")
        md_lines.append("| :--- | :--- | :--- |")
        for f in posture_findings:
            eng_str = f.engine.value if hasattr(f.engine, "value") else str(f.engine)
            headline = str((f.context or {}).get("posture_headline") or f.title)
            md_lines.append(f"| {eng_str} | {f.title} | {headline} |")
        md_lines.append("")
        md_lines.append("---")
        md_lines.append("")

    # 2b. Cross-Engine Attack Paths (the correlation moat)
    attack_paths = load_attack_paths(campaign_id, path=path)
    md_lines.append("## Cross-Engine Attack Paths")
    md_lines.append("")
    if attack_paths:
        md_lines.append(
            "Findings from different engines, correlated into causal chains over the "
            "target's attack surface. Each path links an attacker-controlled input "
            "surface to a high-value impact through a code/authorization weakness a "
            "*different* engine found — evidence no single engine produces alone."
        )
        md_lines.append("")
        for chain in attack_paths:
            engines = ", ".join(chain["engines"])
            md_lines.append(f"### `{chain['chain_id']}` — engines: {engines}")
            md_lines.append("")
            md_lines.append(f"{chain['narrative']}")
            md_lines.append("")
    else:
        md_lines.append(
            "No cross-engine causal chains were correlated for this campaign "
            "(fewer than two engines implicated a shared, connected surface path)."
        )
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
            ver = verification_info(f)
            if ver:
                conf = ver.get("confidence")
                conf_str = f"{float(conf):.2f}" if isinstance(conf, (int, float)) else "n/a"
                md_lines.append(
                    f"- **AI verification:** `{ver.get('status', 'unknown')}` "
                    f"(confidence {conf_str}, backend `{ver.get('backend', 'n/a')}`)"
                )
            ev_hash = _first_evidence_hash(f)
            if ev_hash:
                md_lines.append(f"- **Evidence hash (sha256, 12-char):** `{hash_prefix(ev_hash)}`")
            md_lines.append("")
            md_lines.append("#### Reproduction Guidance")
            for step in repro_steps(f):
                md_lines.append(f"{step}" if step.endswith(":") else f"- {step}")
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
            patches = fix_patches_for(f, campaign_summary)
            if len(patches) > 0:
                md_lines.append("")
                md_lines.append("**Suggested fix patches:**")
                for ptext in patches:
                    md_lines.append("")
                    md_lines.append("```diff")
                    md_lines.append(str(ptext))
                    md_lines.append("```")
            md_lines.append("")
    else:
        md_lines.append("No critical findings have customer-eligible evidence; this is not a claim that no vulnerabilities exist.")
        md_lines.append("")
    md_lines.append("---")
    md_lines.append("")

    # 4z. Not shipped — unverified static candidates / suspected false positives.
    # Transparency without inflation: these never enter the counts above.
    if include_diagnostics and candidates:
        md_lines.append("## Private Diagnostics — Not Shipped (Unverified Candidates)")
        md_lines.append("")
        md_lines.append(
            f"{len(candidates)} detected candidate(s) were **not shipped** as findings: "
            "they rest on static analysis alone, or the verification layer judged "
            "them likely false positives. Static-only hits are false-positive-heavy, "
            "so they are excluded from the finding totals, the posture score and the "
            "remediation plan, and listed here only for transparency."
        )
        md_lines.append("")
        md_lines.append("| ID | Title | Severity | Engine | Basis | Confidence |")
        md_lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
        for f in candidates:
            ver = verification_info(f) or {}
            conf = ver.get("confidence")
            conf_str = f"{float(conf):.2f}" if isinstance(conf, (int, float)) else "n/a"
            sev_str = f.severity.value.upper() if hasattr(f.severity, "value") else str(f.severity).upper()
            eng_str = f.engine.value if hasattr(f.engine, "value") else str(f.engine)
            status = str(ver.get("status") or "unverified")
            basis = f"{TIER_LABELS.get(tier_of(f), 'unverified')}; {status}"
            safe_title = f.title.replace("|", "/")
            md_lines.append(
                f"| `{f.finding_id}` | {safe_title} | {sev_str} | {eng_str} | {basis} | {conf_str} |"
            )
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
        md_lines.append("No customer-verified remediation items are available; this does not establish a clean target.")
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")

    # 6. Fix Verification / Retest Section
    md_lines.append("## Fix Verification & Retest")
    md_lines.append("")
    md_lines.append("Status tracking for vulnerability remediation and verification across findings.")
    md_lines.append("")
    md_lines.append("### Status Summary")
    md_lines.append("")
    n_fixed = status_counts.get("fixed", 0)
    n_still_vulnerable = status_counts.get("reproduced", 0)
    n_untested = len(findings) - n_fixed - n_still_vulnerable
    if retest_note:
        md_lines.append(f"- **{retest_note}**")
    else:
        md_lines.append(f"- **Summary:** {n_fixed} fixed / {n_still_vulnerable} still vulnerable / {n_untested} untested")
        md_lines.append(f"- **Open (Pending Retest):** {status_counts.get('open', 0)}")
        md_lines.append(f"- **Fixed / Verified:** {n_fixed}")
        md_lines.append(f"- **Reproduced:** {n_still_vulnerable}")
        md_lines.append(f"- **Rejected:** {status_counts.get('rejected', 0)}")
        md_lines.append(f"- **False Positive:** {status_counts.get('false_positive', 0)}")
    md_lines.append("")
    md_lines.append("### Fix Verification Table")
    md_lines.append("")
    retested_findings = [
        f for f in findings
        if (f.status.value if hasattr(f.status, "value") else str(f.status).lower()) in ("fixed", "reproduced")
    ]
    if retested_findings:
        md_lines.append("| Finding | Engine | Previous -> Current Status | Verification |")
        md_lines.append("| :--- | :--- | :--- | :--- |")
        for f in retested_findings:
            eng_str = f.engine.value if hasattr(f.engine, "value") else str(f.engine)
            curr_st = f.status.value if hasattr(f.status, "value") else str(f.status).lower()

            prev_st = "open"
            has_verified_delta = False
            for ev in f.evidence:
                if ev.kind == "hardening_delta":
                    if ev.verified:
                        has_verified_delta = True
                    if isinstance(ev.payload, dict) and ev.payload.get("previous_status"):
                        prev_st = str(ev.payload["previous_status"]).lower()
            if prev_st == "open" and isinstance(f.context, dict) and f.context.get("previous_status"):
                prev_st = str(f.context["previous_status"]).lower()

            status_transition = f"{prev_st} -> {curr_st}"

            if has_verified_delta:
                verif_str = "Fix proven" if curr_st == "fixed" else "Still reproducible"
            else:
                verif_str = "Unverified"

            safe_title = f.title.replace("|", "/")
            finding_label = f"`{f.finding_id}`: {safe_title}"
            md_lines.append(
                f"| {finding_label} | {eng_str} | {status_transition} | {verif_str} |"
            )
    elif not retest_note:
        md_lines.append("No findings have been retested.")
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
    campaign_summary: dict[str, Any] | None = None,
    confirmed_only: bool = False,
    include_diagnostics: bool = False,
    retest_note: str | None = None,
    allow_empty: bool = False,
    require_attestation: bool = False,
) -> str:
    """Generate the branded, print-ready HTML assessment report for a campaign.

    allow_empty: internal/testing only — publication paths must never set it.
    """
    ctx = _report_context(
        campaign_id,
        client=client,
        target=target,
        scope=scope,
        date=date,
        path=path,
        campaign_summary=campaign_summary,
        require_attestation=require_attestation,
    )
    diagnostic_rows = _set_diagnostic_view(ctx, include_diagnostics, confirmed_only)
    campaign_summary = ctx.get("campaign_summary")
    # Publication gate 0/1: refuse to render a zeroed or inconsistent report.
    assert_renderable(
        ctx["findings"],
        campaign_summary,
        allow_empty=allow_empty,
        detected=diagnostic_rows,
    )
    ctx["campaign_summary"] = campaign_summary
    ctx["retest_note"] = retest_note
    ctx.setdefault("precision_stats", precision_stats(ctx["findings"]))
    ctx["engine_roles"] = ENGINE_ROLES
    ctx["all_engines"] = ALL_ENGINES
    ctx["remediation"] = {f.finding_id: _get_remediation(f) for f in ctx["findings"]}
    title = f"Security Assessment Report - {campaign_id}"
    return render_report_html(ctx, title=title)
