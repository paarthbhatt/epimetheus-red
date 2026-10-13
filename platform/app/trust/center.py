"""Trust Center — public-safe, shareable HTML proof page for AI security posture."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from app.graph.store import get_connection
    from app.report.generator import ALL_ENGINES, ENGINE_ROLES, SEVERITY_ORDER, load_campaign_findings
    from app.report.brand import (
        BASE_CSS,
        SEV_WEIGHT,
        SEVERITIES,
        compute_posture as _compute_posture,
        esc,
        inject_logo,
        lockup,
        posture_band as _posture_band,
        severity_badge,
    )
    from app.report.html import redact_secrets
    from app.schema.models import Finding, FindingStatus, Severity
except ImportError:
    from graph.store import get_connection
    from report.generator import ALL_ENGINES, ENGINE_ROLES, SEVERITY_ORDER, load_campaign_findings
    from report.brand import (
        BASE_CSS,
        SEV_WEIGHT,
        SEVERITIES,
        compute_posture as _compute_posture,
        esc,
        inject_logo,
        lockup,
        posture_band as _posture_band,
        severity_badge,
    )
    from report.html import redact_secrets
    from schema.models import Finding, FindingStatus, Severity

# Internal path pattern — strip anything that looks like an absolute filesystem path
_INTERNAL_PATH_RE = re.compile(r"(?:/[\w._-]+){3,}")
# Home directories even when short (/home/<user>, ~/<user>)
_HOME_PATH_RE = re.compile(r"(?:/home|/Users|/root|~)/[\w._-]+/?")
# Key-like high-entropy tokens: long hex / base64url secrets riding free text
_HEX_SECRET_RE = re.compile(r"\b[0-9a-fA-F]{32,}\b")
_KEYVAL_RE = re.compile(
    r"(?i)\b(secret|token|api[_-]?key|apikey|access[_-]?key|password|passwd|credential)s?\b(\s*[:=]\s*)([\"']?)[^\s\"',;{}]{8,}\3"
)
_KNOWN_TOKEN_RE = re.compile(
    r"\b(sk-[a-zA-Z0-9_-]{16,}|gh[pousr]_[a-zA-Z0-9]{16,}|xox[baprs]-[a-zA-Z0-9-]{8,}|AKIA[0-9A-Z]{16}|glpat-[a-zA-Z0-9_-]{16,})\b"
)
# MCP server command lines (mcpServers configs, npx/uvx/docker stdio launches)
_MCP_CMD_RE = re.compile(
    r"(?i)\"?mcpServers\"?|\"?command\"?\s*[:=]\s*\"?(?:npx|uvx|docker|node|python[3]?|deno|bun)\b[^\n\"}]*|(?:npx|uvx)\s+(?:-[a-z]\s+)*@?[\w./@-]+[^\n\"}]*"
)


def _scrub_paths(text: str) -> str:
    """Public-safety scrub: absolute/home paths, key-like secrets, known token
    formats and MCP server command lines never reach the public page."""
    text = _MCP_CMD_RE.sub("«REDACTED»", text)
    text = _KEYVAL_RE.sub(r"\1\2\3«REDACTED»\3", text)
    text = _KNOWN_TOKEN_RE.sub("«REDACTED»", text)
    text = _INTERNAL_PATH_RE.sub("«REDACTED»", text)
    text = _HOME_PATH_RE.sub("«REDACTED»", text)
    text = _HEX_SECRET_RE.sub("«REDACTED»", text)
    return text


def _load_eval_matrix() -> list[dict[str, Any]]:
    """Read-only load of the known-truth evaluation matrix (external-validation
    results). Returns [] when the file is absent or unreadable."""
    import json

    candidates = [
        Path(__file__).resolve().parents[3]
        / "external-validation" / "results" / "eval" / "_matrix.json",
        Path("external-validation/results/eval/_matrix.json"),
    ]
    for p in candidates:
        try:
            if p.is_file():
                data = json.loads(p.read_text(encoding="utf-8"))
                return data if isinstance(data, list) else []
        except Exception:
            continue
    return []


def _accuracy_framing(findings: list[Finding], matrix: list[dict[str, Any]]) -> str:
    """Honest accuracy framing: measured ranges from the known-truth suites
    (never a single asserted number), plus the verification backend + model
    actually used on this campaign's findings."""
    # Backend / model recorded on this campaign's verification evidence
    backend = model = None
    for f in findings:
        for ev in f.evidence:
            if ev.kind == "llm_verification" and isinstance(ev.payload, dict):
                backend = backend or ev.payload.get("backend")
                model = model or ev.payload.get("model")
        ver = f.context.get("verification") if isinstance(f.context, dict) else None
        if isinstance(ver, dict):
            backend = backend or ver.get("backend")
            model = model or ver.get("model")
    lines: list[str] = []
    if backend:
        model_str = f" (model <code>{esc(str(model))}</code>)" if model else ""
        lines.append(
            f"<p><strong>AI verification backend:</strong> <code>{esc(str(backend))}</code>{model_str}. "
            "It annotates every finding; it never deletes one.</p>"
        )
    recalls = [float(m["recall"]) for m in matrix if isinstance(m.get("recall"), (int, float))]
    precisions: list[float] = []
    for m in matrix:
        v = m.get("verify")
        if isinstance(v, dict):
            confirmed = v.get("confirmed") or 0
            denom = confirmed + (v.get("needs_review") or 0) + (v.get("suspected_fp") or 0)
            if denom:
                precisions.append(confirmed / denom)
    if recalls:
        lines.append(
            f"<p><strong>Measured detection:</strong> on known-truth suites with seeded, "
            f"hand-verified bugs, detection recall ranged "
            f"<span class=\"num\">{min(recalls) * 100:.0f}%&ndash;{max(recalls) * 100:.0f}%</span> "
            f"across {len(recalls)} evaluated targets."
        )
        if precisions:
            lines.append(
                f" Verification precision (confirmed share of verified findings) ranged "
                f"<span class=\"num\">{min(precisions) * 100:.0f}%&ndash;{max(precisions) * 100:.0f}%</span>. "
                "These are measurements on fixed ground-truth sets, not guarantees for your stack.</p>"
            )
        else:
            lines.append("</p>")
    else:
        lines.append(
            "<p><strong>Measured accuracy:</strong> our verification layer is scored against "
            "known-truth suites; published ranges replace single-number claims.</p>"
        )
    lines.append(
        "<p><strong>Policy: no finding ships unverified.</strong> Every finding on a client "
        "report has passed through the AI verification layer and carries a recorded status "
        "(confirmed / needs review / suspected false positive). Suspected false positives are "
        "reported separately and never shipped as findings.</p>"
    )
    return "\n      ".join(lines)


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

    client_name = metadata.get("client")
    n_exercised = sum(1 for e in ALL_ENGINES if e in engines_fired)
    n_reproduced = sum(1 for f in findings if f.status == FindingStatus.REPRODUCED)

    # Engine tiles: all five platform engines, exercised or not
    engine_tiles = []
    for eng_name in ALL_ENGINES:
        role = ENGINE_ROLES.get(eng_name, "")
        eng_count = sum(1 for f in findings if (f.engine.value if hasattr(f.engine, "value") else str(f.engine)) == eng_name)
        exercised = eng_name in engines_fired
        status_str = f"{eng_count} finding{'s' if eng_count != 1 else ''}" if exercised else "not exercised"
        engine_tiles.append(
            f'<div class="engine{" on" if exercised else ""}">'
            f'<div class="engine-name">{esc(eng_name.title())}</div>'
            f'<div class="engine-role">{esc(role)}</div>'
            f'<div class="engine-status"><i></i>{esc(status_str)}</div>'
            "</div>"
        )
    engine_grid = "\n".join(engine_tiles)

    # Severity rows
    sev_rows = []
    for sev_name in SEVERITIES:
        count = by_severity.get(sev_name, 0)
        share = (count / n_total * 100) if n_total else 0
        sev_rows.append(
            "<tr>"
            f"<td>{severity_badge(sev_name)}</td>"
            f'<td class="n num">{count}</td>'
            f'<td><span class="meter"><i class="m-{sev_name}" style="width:{share:.2f}%"></i></span></td>'
            "</tr>"
        )
    sev_table = "\n".join(sev_rows)

    gauge = "".join(f'<span class="{"on" if i * 5 < posture_score else ""}"></span>' for i in range(20))
    subject = esc(client_name) if client_name else "AI Security Posture"
    title_subject = f"{client_name} - " if client_name else ""
    stamp = (
        f'<div class="stamp">{verified_fix_count} fix{"es" if verified_fix_count != 1 else ""} verified by replay retest</div>'
        if verified_fix_count > 0
        else ""
    )
    weights = ", ".join(f"{k} {v}" for k, v in SEV_WEIGHT.items() if v)
    eval_matrix = _load_eval_matrix()
    methodology_html = _accuracy_framing(findings, eval_matrix)
    engines_line = ", ".join(f"{e} ({ENGINE_ROLES.get(e, 'custom engine')})" for e in ALL_ENGINES)
    loop_steps = "".join(
        f'<li><span class="step-n">{i:02d}</span>{name}</li>'
        for i, name in enumerate(["Discover", "Attack", "Reproduce", "Fix", "Retest", "Prove"], start=1)
    )

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="color-scheme" content="dark light">
  <meta name="robots" content="noindex">
  <meta property="og:title" content="Trust Center - {subject}">
  <meta property="og:description" content="Posture score {posture_score}/100 ({esc(band)}). {verified_fix_count} fixes verified. Last assessed {esc(last_assessed)}.">
  <title>Trust Center - {esc(title_subject)}{esc(campaign_id)}</title>
  <style>{BASE_CSS}
    .trust-container {{ max-width: 1040px; margin: 0 auto; padding: 0 32px 64px; }}
    .topbar {{
      display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap;
      padding: 22px 0; border-bottom: 1px solid var(--er-border);
    }}
    .topbar .asof {{ font-family: var(--font-mono); font-size: 12px; color: var(--er-text-dim); }}
    .topbar .asof b {{ color: var(--er-silver); font-weight: 500; }}
    .hero {{
      display: grid; grid-template-columns: minmax(0, 1.4fr) minmax(280px, 1fr); gap: 40px;
      align-items: end; padding: 64px 0 40px; position: relative;
    }}
    .hero h1 {{
      margin: 12px 0 14px; font-family: var(--font-display); font-weight: 600;
      font-size: 44px; line-height: 1.05; letter-spacing: 0.04em; text-transform: uppercase;
      color: var(--er-silver-hi);
    }}
    .hero p {{ margin: 0; color: var(--er-text-dim); max-width: 520px; }}
    .hero p code {{ font-size: 12.5px; color: var(--er-silver-mid); }}
    .hero .stamp {{ margin-top: 24px; }}
    .posture-score {{ background: var(--er-surface); border: 1px solid var(--er-border); padding: 24px 26px 22px; position: relative; }}
    .posture-score::before {{ content: ""; position: absolute; left: -1px; top: -1px; width: 56px; height: 2px; background: var(--er-silver-mid); }}
    .posture-score .score {{
      font-family: var(--font-display); font-weight: 600; font-size: 76px; line-height: 1;
      color: var(--er-silver-hi); margin: 10px 0 4px;
    }}
    .posture-score .score small {{ font-size: 20px; color: var(--er-text-faint); margin-left: 6px; }}
    .posture-score .band {{
      font-family: var(--font-display); text-transform: uppercase; letter-spacing: 0.16em;
      font-size: 14px; color: var(--er-silver); margin-bottom: 16px;
    }}
    .posture-score .label {{ font-size: 11.5px; color: var(--er-text-faint); margin-top: 12px; }}
    .stat-grid {{
      display: grid; grid-template-columns: repeat(5, 1fr); gap: 1px;
      background: var(--er-border); border: 1px solid var(--er-border);
    }}
    .stat-card {{ background: var(--er-bg); padding: 18px 20px; }}
    .stat-card .stat-value {{ font-family: var(--font-display); font-weight: 600; font-size: 32px; line-height: 1.1; color: var(--er-silver-hi); }}
    .stat-card .stat-label {{ font-size: 12px; color: var(--er-text-dim); margin-top: 4px; }}
    .loop {{ list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(6, 1fr); border: 1px solid var(--er-border); }}
    .loop li {{
      padding: 14px 16px; border-right: 1px solid var(--er-border);
      font-family: var(--font-display); text-transform: uppercase; letter-spacing: 0.14em;
      font-size: 12px; color: var(--er-silver);
    }}
    .loop li:last-child {{ border-right: none; }}
    .loop .step-n {{ display: block; font-family: var(--font-mono); font-size: 11px; color: var(--er-text-faint); letter-spacing: 0.04em; margin-bottom: 4px; }}
    .two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 32px; }}
    .engines {{ display: grid; gap: 1px; background: var(--er-border); border: 1px solid var(--er-border); }}
    .engine {{ background: var(--er-bg); padding: 12px 16px; display: grid; grid-template-columns: 1fr auto; gap: 2px 16px; }}
    .engine-name {{ font-family: var(--font-display); text-transform: uppercase; letter-spacing: 0.14em; font-size: 13px; color: var(--er-text-faint); }}
    .engine.on .engine-name {{ color: var(--er-silver-hi); }}
    .engine-role {{ grid-column: 1; font-size: 12px; color: var(--er-text-faint); }}
    .engine-status {{ grid-column: 2; grid-row: 1 / span 2; align-self: center; font-family: var(--font-mono); font-size: 12px; color: var(--er-text-faint); display: flex; align-items: center; gap: 8px; }}
    .engine-status i {{ width: 7px; height: 7px; transform: rotate(45deg); box-shadow: inset 0 0 0 1px var(--er-text-faint); }}
    .engine.on .engine-status {{ color: var(--er-silver-mid); }}
    .engine.on .engine-status i {{ background: var(--er-silver-mid); box-shadow: none; }}
    .verify {{ background: var(--er-surface); border: 1px solid var(--er-border); padding: 20px 22px; font-size: 15px; }}
    .verify strong {{ color: var(--er-silver-hi); }}
    .method {{ font-size: 13px; color: var(--er-text-dim); max-width: 780px; }}
    .method p {{ margin: 0 0 8px; }}
    .footer {{
      margin-top: 56px; padding-top: 18px; border-top: 1px solid var(--er-border);
      display: flex; justify-content: space-between; flex-wrap: wrap; gap: 12px;
      font-size: 12px; color: var(--er-text-faint);
    }}
    @media screen and (max-width: 820px) {{
      .trust-container {{ padding: 0 18px 48px; }}
      .hero, .two-col {{ grid-template-columns: 1fr; }}
      .hero {{ padding-top: 40px; }}
      .hero h1 {{ font-size: 32px; }}
      .stat-grid {{ grid-template-columns: repeat(2, 1fr); }}
      .loop {{ grid-template-columns: repeat(3, 1fr); }}
      .loop li:nth-child(3) {{ border-right: none; }}
      .loop li:nth-child(-n+3) {{ border-bottom: 1px solid var(--er-border); }}
    }}
    @media print {{
      :root {{
        --er-bg: #FFFFFF; --er-surface: #FFFFFF; --er-surface-2: #F1F2F4; --er-border: #C9CDD2;
        --er-text: #111316; --er-text-dim: #3C4148; --er-text-faint: #5E646C;
        --er-silver-hi: #0B0C0E; --er-silver: #16181C; --er-silver-mid: #1F2227; --er-silver-lo: #4A4F57;
      }}
      * {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
      body {{ font-size: 10pt; }}
      .trust-container {{ max-width: 100%; padding: 0; }}
      .topbar {{ background: #0B0C0E; padding: 14px 18px; --er-silver: #E8E8E8; --er-text-dim: #A8AEB5; }}
      .section, .stat-grid, .posture-score, .engines {{ break-inside: avoid; page-break-inside: avoid; }}
    }}
  </style>
</head>
<body>
  <div class="trust-container">
    <header class="topbar">
      {lockup("Trust Center")}
      <div class="asof">Last tested <b>{esc(last_assessed)}</b></div>
    </header>

    <section class="hero">
      <div>
        <div class="eyebrow">Trust Center &middot; AI security posture</div>
        <h1>{subject}</h1>
        <p>Security posture measured by an Epimetheus Red assessment. Campaign <code>{esc(campaign_id)}</code>.</p>
        {stamp}
      </div>
      <div class="posture-score">
        <div class="eyebrow">Posture score</div>
        <div class="score num">{posture_score}<small>/ 100</small></div>
        <div class="band">{esc(band)}</div>
        <div class="gauge" aria-hidden="true">{gauge}</div>
        <div class="label">Posture Score (0&ndash;100)</div>
      </div>
    </section>

    <div class="stat-grid">
      <div class="stat-card"><div class="stat-value num">{n_total}</div><div class="stat-label">Total Findings</div></div>
      <div class="stat-card"><div class="stat-value num">{n_fixed}</div><div class="stat-label">Fixes Applied</div></div>
      <div class="stat-card"><div class="stat-value num">{verified_fix_count}</div><div class="stat-label">Fixes Verified</div></div>
      <div class="stat-card"><div class="stat-value num">{n_reproduced}</div><div class="stat-label">Still Reproducible</div></div>
      <div class="stat-card"><div class="stat-value num">{n_exercised}</div><div class="stat-label">Engines Exercised (of {len(ALL_ENGINES)})</div></div>
    </div>

    <section class="section">
      <div class="section-head"><span class="section-index">01</span><h2>How posture is proven</h2></div>
      <ol class="loop">{loop_steps}</ol>
      <div class="verify" style="margin-top:16px">
        <strong>Attack &rarr; Fix &rarr; Verified:</strong> {verified_fix_count} of {n_total} findings have verified fixes &mdash;
        the original exploit input was replayed after the fix and no longer succeeded.
      </div>
    </section>

    <div class="two-col">
      <section class="section">
        <div class="section-head"><span class="section-index">02</span><h2>Severity Breakdown</h2></div>
        <div class="table-wrap"><table>
          <thead><tr><th>Severity</th><th class="n">Count</th><th>Share</th></tr></thead>
          <tbody>
{sev_table}
          </tbody>
        </table></div>
      </section>

      <section class="section">
        <div class="section-head"><span class="section-index">03</span><h2>Engine Coverage</h2></div>
        <div class="engines">
{engine_grid}
        </div>
      </section>
    </div>

    <section class="section method">
      <div class="section-head"><span class="section-index">04</span><h2>Method &amp; methodology</h2></div>
      <p>Posture score is 100 minus a weighted count of findings recorded in this campaign ({esc(weights)}), floored at 0.</p>
      <p><strong>Engines used:</strong> {esc(engines_line)}.</p>
      {methodology_html}
      <p>Every figure on this page is computed from recorded campaign data. Finding details, internal paths and credentials are withheld from this public page; the full evidence lives in the private assessment report.</p>
    </section>

    <div class="footer">
      <span>Last assessed: {esc(last_assessed)}</span>
      <span>Generated by Epimetheus Red Platform</span>
    </div>
  </div>
</body>
</html>
"""
    # Scrub secrets and internal paths, then embed the logo (after scrubbing,
    # so the base64 payload is never touched by the path/secret patterns).
    page_html = redact_secrets(page_html)
    page_html = _scrub_paths(page_html)
    return inject_logo(page_html)
