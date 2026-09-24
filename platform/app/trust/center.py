"""Trust Center — public-safe, shareable HTML proof page for AI security posture."""
from __future__ import annotations

import html
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from app.graph.store import get_connection
    from app.report.generator import ALL_ENGINES, ENGINE_ROLES, SEVERITY_ORDER, load_campaign_findings
    from app.report.html import redact_secrets
    from app.schema.models import Finding, FindingStatus, Severity
except ImportError:
    from graph.store import get_connection
    from report.generator import ALL_ENGINES, ENGINE_ROLES, SEVERITY_ORDER, load_campaign_findings
    from report.html import redact_secrets
    from schema.models import Finding, FindingStatus, Severity

# Same weights as app/web/app.js SEV_WEIGHT
SEV_WEIGHT: dict[str, int] = {
    "critical": 15,
    "high": 8,
    "medium": 3,
    "low": 1,
    "info": 0,
}

# Internal path pattern — strip anything that looks like an absolute filesystem path
_INTERNAL_PATH_RE = re.compile(r"(?:/[\w._-]+){3,}")


def _compute_posture(by_severity: dict[str, int]) -> int:
    penalty = 0
    for sev, count in by_severity.items():
        penalty += SEV_WEIGHT.get(sev, 0) * count
    return max(0, 100 - penalty)


def _posture_band(score: int) -> str:
    if score >= 90:
        return "Excellent"
    if score >= 75:
        return "Good"
    if score >= 50:
        return "Fair"
    return "Needs Improvement"


def _band_color(band: str) -> str:
    return {
        "Excellent": "#166534",
        "Good": "#1e40af",
        "Fair": "#854d0e",
        "Needs Improvement": "#991b1b",
    }.get(band, "#374151")


def _scrub_paths(text: str) -> str:
    return _INTERNAL_PATH_RE.sub("«REDACTED»", text)


def build_trust_center(
    campaign_id: str,
    *,
    path: str | Path | None = None,
) -> str:
    """Build a public-safe Trust Center HTML page for a campaign.

    Returns self-contained HTML string with:
    - Posture score + band (same weight formula as app.js)
    - Counts by severity, engines exercised (all 5 names)
    - Fixes verified tally (Attack->Fix->Verified count)
    - Last-assessed date
    - No raw secrets/PII, no internal file paths
    """
    metadata, raw_findings = load_campaign_findings(campaign_id, path=path)
    findings = sorted(
        raw_findings,
        key=lambda f: (SEVERITY_ORDER.get(f.severity, 99), f.finding_id),
    )

    # Severity counts
    by_severity: dict[str, int] = {s.value: 0 for s in Severity}
    for f in findings:
        sev = f.severity.value if hasattr(f.severity, "value") else str(f.severity).lower()
        by_severity[sev] = by_severity.get(sev, 0) + 1

    # Posture score
    posture_score = _compute_posture(by_severity)
    band = _posture_band(posture_score)
    band_color = _band_color(band)

    # Engines exercised
    engines_fired: set[str] = set()
    for f in findings:
        eng = f.engine.value if hasattr(f.engine, "value") else str(f.engine).lower()
        engines_fired.add(eng)

    # Fixes verified (status == fixed)
    n_fixed = sum(1 for f in findings if f.status == FindingStatus.FIXED)
    n_total = len(findings)

    # Attack -> Fix -> Verified count: findings that are fixed AND have a verified hardening_delta
    verified_fix_count = 0
    for f in findings:
        if f.status != FindingStatus.FIXED:
            continue
        for ev in f.evidence:
            if ev.kind == "hardening_delta" and ev.verified:
                verified_fix_count += 1
                break

    # Last-assessed date
    last_assessed = metadata.get("date")
    if not last_assessed and findings:
        latest = max(f.last_seen for f in findings)
        last_assessed = latest.strftime("%Y-%m-%d")
    if not last_assessed:
        last_assessed = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # Build engine rows
    engine_rows = []
    for eng_name in ALL_ENGINES:
        role = ENGINE_ROLES.get(eng_name, "")
        eng_count = sum(1 for f in findings if (f.engine.value if hasattr(f.engine, "value") else str(f.engine)) == eng_name)
        status_str = f"{eng_count} finding{'s' if eng_count != 1 else ''}" if eng_name in engines_fired else "not exercised"
        engine_rows.append(f"""<tr>
<td>{html.escape(eng_name.title())}</td>
<td>{html.escape(role)}</td>
<td>{html.escape(status_str)}</td>
</tr>""")

    engine_table = "\n".join(engine_rows)

    # Severity rows
    sev_rows = []
    for sev_name in ["critical", "high", "medium", "low", "info"]:
        count = by_severity.get(sev_name, 0)
        sev_rows.append(f"""<tr>
<td><span class="badge badge-{sev_name}">{html.escape(sev_name.upper())}</span></td>
<td>{count}</td>
</tr>""")
    sev_table = "\n".join(sev_rows)

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Trust Center - {html.escape(campaign_id)}</title>
  <style>
    :root {{
      --font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
      --bg-color: #ffffff;
      --text-main: #1f2937;
      --text-muted: #4b5563;
      --border-color: #e5e7eb;
      --table-border: #d1d5db;
      --table-header-bg: #f9fafb;
      --code-bg: #f3f4f6;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      font-family: var(--font-family);
      color: var(--text-main);
      background-color: var(--bg-color);
      line-height: 1.6;
      margin: 0;
      padding: 2.5rem 1.5rem;
    }}
    .trust-container {{
      max-width: 900px;
      margin: 0 auto;
    }}
    h1 {{
      font-size: 2.1rem;
      border-bottom: 2px solid var(--border-color);
      padding-bottom: 0.6rem;
      margin-top: 0;
      color: #111827;
      letter-spacing: -0.02em;
    }}
    h2 {{
      font-size: 1.45rem;
      border-bottom: 1px solid var(--border-color);
      padding-bottom: 0.35rem;
      margin-top: 2.2rem;
      margin-bottom: 0.8rem;
      color: #1f2937;
    }}
    .posture-score {{
      text-align: center;
      margin: 2rem 0;
    }}
    .posture-score .score {{
      font-size: 4rem;
      font-weight: 700;
      color: {band_color};
    }}
    .posture-score .band {{
      font-size: 1.4rem;
      font-weight: 600;
      color: {band_color};
    }}
    .posture-score .label {{
      font-size: 0.9rem;
      color: var(--text-muted);
      margin-top: 0.3rem;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 1.2rem 0;
      font-size: 0.92rem;
    }}
    th, td {{
      border: 1px solid var(--table-border);
      padding: 0.6rem 0.85rem;
      text-align: left;
    }}
    th {{
      background-color: var(--table-header-bg);
      font-weight: 600;
      color: #111827;
    }}
    tr:nth-child(even) {{
      background-color: #f9fafb;
    }}
    .stat-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 1rem;
      margin: 1.5rem 0;
    }}
    .stat-card {{
      border: 1px solid var(--border-color);
      border-radius: 8px;
      padding: 1rem 1.2rem;
      text-align: center;
    }}
    .stat-card .stat-value {{
      font-size: 2rem;
      font-weight: 700;
      color: #111827;
    }}
    .stat-card .stat-label {{
      font-size: 0.85rem;
      color: var(--text-muted);
    }}
    .badge {{
      display: inline-block;
      padding: 0.15rem 0.5rem;
      font-size: 0.75rem;
      font-weight: 600;
      border-radius: 4px;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }}
    .badge-critical {{ background-color: #fee2e2; color: #991b1b; border: 1px solid #f87171; }}
    .badge-high {{ background-color: #ffedd5; color: #9a3412; border: 1px solid #fb923c; }}
    .badge-medium {{ background-color: #fef9c3; color: #854d0e; border: 1px solid #facc15; }}
    .badge-low {{ background-color: #dbeafe; color: #1e40af; border: 1px solid #60a5fa; }}
    .badge-info {{ background-color: #f3f4f6; color: #374151; border: 1px solid #d1d5db; }}
    .footer {{
      margin-top: 3rem;
      padding-top: 1rem;
      border-top: 1px solid var(--border-color);
      font-size: 0.85rem;
      color: var(--text-muted);
      text-align: center;
    }}
    @media print {{
      body {{ padding: 0; font-size: 10pt; }}
      .trust-container {{ max-width: 100%; }}
    }}
  </style>
</head>
<body>
  <div class="trust-container">
    <h1>Trust Center</h1>
    <p>AI Security Posture — Campaign <code>{html.escape(campaign_id)}</code></p>

    <div class="posture-score">
      <div class="score">{posture_score}</div>
      <div class="band">{html.escape(band)}</div>
      <div class="label">Posture Score (0–100)</div>
    </div>

    <div class="stat-grid">
      <div class="stat-card">
        <div class="stat-value">{n_total}</div>
        <div class="stat-label">Total Findings</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">{n_fixed}</div>
        <div class="stat-label">Fixes Applied</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">{verified_fix_count}</div>
        <div class="stat-label">Fixes Verified</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">{len(engines_fired)}</div>
        <div class="stat-label">Engines Exercised</div>
      </div>
    </div>

    <h2>Severity Breakdown</h2>
    <table>
      <thead><tr><th>Severity</th><th>Count</th></tr></thead>
      <tbody>
{sev_table}
      </tbody>
    </table>

    <h2>Engine Coverage</h2>
    <table>
      <thead><tr><th>Engine</th><th>Role</th><th>Status</th></tr></thead>
      <tbody>
{engine_table}
      </tbody>
    </table>

    <h2>Fix Verification</h2>
    <p><strong>Attack → Fix → Verified:</strong> {verified_fix_count} of {n_total} findings have verified fixes.</p>

    <div class="footer">
      Last assessed: {html.escape(last_assessed)}<br>
      Generated by Epimetheus Red Platform
    </div>
  </div>
</body>
</html>
"""
    # Scrub secrets and internal paths
    page_html = redact_secrets(page_html)
    page_html = _scrub_paths(page_html)
    return page_html
