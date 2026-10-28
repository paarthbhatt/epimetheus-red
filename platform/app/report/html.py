"""HTML renderer for Epimetheus Red assessment reports.

Two entry points:
- ``render_report_html`` renders the branded client report straight from the
  structured campaign context built by ``app.report.generator``.
- ``render_html`` renders arbitrary report markdown inside the same branded
  shell (kept for callers that only hold markdown).

Output is a single self-contained HTML file: dark-primary on screen, a light
high-contrast stylesheet for print/PDF, logo inlined, zero external requests.
"""
from __future__ import annotations

import html
import json
import re
from typing import Any


def _gen():
    """Generator helpers, resolved at call time (generator imports this module
    at import time — a call-time import avoids the circular dependency)."""
    try:
        from app.report import generator as g
    except ImportError:
        import report.generator as g
    return g

try:
    from app.report.brand import (
        BASE_CSS,
        SEVERITIES,
        compute_posture,
        enum_value,
        esc,
        inject_logo,
        lockup,
        posture_band,
        severity_badge,
        status_badge,
    )
except ImportError:
    from report.brand import (
        BASE_CSS,
        SEVERITIES,
        compute_posture,
        enum_value,
        esc,
        inject_logo,
        lockup,
        posture_band,
        severity_badge,
        status_badge,
    )


def _format_inline(text: str) -> str:
    """Format inline markdown elements (bold, code, links, badges)."""
    # Replace backtick code spans
    def _code_sub(match: re.Match) -> str:
        content = html.escape(match.group(1))
        return f"<code>{content}</code>"

    # Extract code spans first to avoid modifying inside them
    code_spans: list[str] = []
    def _save_code(m: re.Match) -> str:
        code_spans.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00CODE_{len(code_spans)-1}\x00"

    text = re.sub(r"`([^`]+)`", _save_code, text)

    # HTML escape the remaining text
    text = html.escape(text)

    # Bold: **text**
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)

    # Italic: *text*
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)

    # Restore code spans
    for i, span in enumerate(code_spans):
        text = text.replace(f"&amp;#0;CODE_{i}&amp;#0;", span)
        text = text.replace(f"\x00CODE_{i}\x00", span)

    # Style severity badges if present
    for sev, cls in [
        ("CRITICAL", "badge-critical"),
        ("HIGH", "badge-high"),
        ("MEDIUM", "badge-medium"),
        ("LOW", "badge-low"),
        ("INFO", "badge-info"),
    ]:
        text = re.sub(
            rf"\b\[?({sev})\]?\b",
            rf'<span class="badge {cls}">\1</span>',
            text,
        )

    # Style status badges
    for st, cls in [
        ("open", "badge-open"),
        ("fixed", "badge-fixed"),
        ("reproduced", "badge-reproduced"),
        ("rejected", "badge-info"),
        ("false_positive", "badge-info"),
    ]:
        text = re.sub(
            rf"\b({st})\b",
            rf'<span class="badge {cls}">\1</span>',
            text,
            flags=re.IGNORECASE,
        )

    # Style fix verification badges
    text = re.sub(
        r"\b(Fix proven)\b",
        r'<span class="badge badge-fixed">\1</span>',
        text,
    )
    text = re.sub(
        r"\b(Still reproducible)\b",
        r'<span class="badge badge-reproduced">\1</span>',
        text,
    )

    return text


def markdown_to_html(md: str) -> str:
    """Convert markdown text to semantic HTML."""
    lines = md.splitlines()
    html_out: list[str] = []

    in_code_block = False
    code_block_lang = ""
    code_block_lines: list[str] = []

    in_table = False
    table_headers: list[str] = []
    table_rows: list[list[str]] = []

    in_ul = False
    in_ol = False

    def _close_lists():
        nonlocal in_ul, in_ol
        if in_ul:
            html_out.append("</ul>")
            in_ul = False
        if in_ol:
            html_out.append("</ol>")
            in_ol = False

    def _close_table():
        nonlocal in_table, table_headers, table_rows
        if in_table:
            t = ["<table>"]
            if table_headers:
                t.append("<thead><tr>")
                for h in table_headers:
                    t.append(f"<th>{_format_inline(h.strip())}</th>")
                t.append("</tr></thead>")
            if table_rows:
                t.append("<tbody>")
                for row in table_rows:
                    t.append("<tr>")
                    for cell in row:
                        t.append(f"<td>{_format_inline(cell.strip())}</td>")
                    t.append("</tr>")
                t.append("</tbody>")
            t.append("</table>")
            html_out.append("".join(t))
            in_table = False
            table_headers = []
            table_rows = []

    for line in lines:
        stripped = line.strip()

        # Handle fenced code blocks
        if stripped.startswith("```"):
            _close_lists()
            _close_table()
            if in_code_block:
                code_content = html.escape("\n".join(code_block_lines))
                html_out.append(f"<pre><code>{code_content}</code></pre>")
                in_code_block = False
                code_block_lines = []
                code_block_lang = ""
            else:
                in_code_block = True
                code_block_lang = stripped[3:].strip()
            continue

        if in_code_block:
            code_block_lines.append(line)
            continue

        # Handle tables
        if stripped.startswith("|") and stripped.endswith("|"):
            _close_lists()
            cells = [c for c in stripped.split("|")[1:-1]]
            # Check if this is a separator row like | :--- | :--- | or | --- |
            if all(re.match(r"^[\s:-]+$", c) for c in cells):
                continue
            if not in_table:
                in_table = True
                table_headers = cells
            else:
                table_rows.append(cells)
            continue
        else:
            _close_table()

        # Blank line
        if not stripped:
            _close_lists()
            continue

        # Horizontal rule
        if stripped in ("---", "***", "___"):
            _close_lists()
            html_out.append("<hr />")
            continue

        # Headers
        if stripped.startswith("#"):
            _close_lists()
            level = len(stripped) - len(stripped.lstrip("#"))
            header_text = stripped.lstrip("#").strip()
            formatted = _format_inline(header_text)
            if level <= 6:
                html_out.append(f"<h{level}>{formatted}</h{level}>")
            else:
                html_out.append(f"<p><strong>{formatted}</strong></p>")
            continue

        # Bullet lists (- or *)
        if re.match(r"^[-*]\s+", stripped):
            if in_ol:
                html_out.append("</ol>")
                in_ol = False
            if not in_ul:
                html_out.append("<ul>")
                in_ul = True
            item_text = re.sub(r"^[-*]\s+", "", stripped)
            html_out.append(f"<li>{_format_inline(item_text)}</li>")
            continue

        # Numbered lists (1. , 2. )
        if re.match(r"^\d+\.\s+", stripped):
            if in_ul:
                html_out.append("</ul>")
                in_ul = False
            if not in_ol:
                html_out.append("<ol>")
                in_ol = True
            item_text = re.sub(r"^\d+\.\s+", "", stripped)
            html_out.append(f"<li>{_format_inline(item_text)}</li>")
            continue

        # Close open lists for regular paragraphs
        _close_lists()

        # Regular paragraph
        html_out.append(f"<p>{_format_inline(stripped)}</p>")

    _close_lists()
    _close_table()
    if in_code_block:
        code_content = html.escape("\n".join(code_block_lines))
        html_out.append(f"<pre><code>{code_content}</code></pre>")

    return "\n".join(html_out)


def redact_secrets(text: str) -> str:
    """Redact real-looking credentials and secrets with «REDACTED»."""
    # 1. Private keys
    text = re.sub(
        r"-----BEGIN [A-Z0-9_-]+ PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9_-]+ PRIVATE KEY-----",
        "«REDACTED»",
        text,
    )
    # 2. Key-value secrets in JSON / YAML / config
    text = re.sub(
        r"""(?i)(["']?(?:api[_-]?key|client[_-]?secret|secret|password|passwd|auth[_-]?token|access[_-]?token|private[_-]?key)["']?\s*[:=]\s*["'])(?:(?!\«REDACTED\»)[^"'\n\r]{6,})(["'])""",
        r"\g<1>«REDACTED»\g<2>",
        text,
    )
    # 2b. Unquoted key-value or inline mentions: e.g. "password supersecretpassword123", "password: supersecretpassword123"
    text = re.sub(
        r"""(?i)\b(api[_-]?key|client[_-]?secret|secret|password|passwd|auth[_-]?token|access[_-]?token|private[_-]?key)\b(\s*[:=]?\s*)(?!«REDACTED»|is\b|was\b|has\b|must\b|should\b|policy\b|reset\b|protection\b|management\b|generation\b|rotation\b|requirements?\b|validation\b|verification\b|strength\b|complexity\b|length\b)(["']?)([a-zA-Z0-9_\-\.!@#$%^&*]{6,})\b\3""",
        r"\1\2\3«REDACTED»\3",
        text,
    )
    # 3. Known token formats (OpenAI, GitHub, AWS, etc.)
    text = re.sub(
        r"\b(AKIA|ASIA)[0-9A-Z]{16}\b",
        "«REDACTED»",
        text,
    )
    text = re.sub(
        r"\b(sk-[a-zA-Z0-9_-]{20,}|ghp_[a-zA-Z0-9]{20,}|gho_[a-zA-Z0-9]{20,}|xox[baprs]-[a-zA-Z0-9-]{10,}|glpat-[a-zA-Z0-9_-]{20,})\b",
        "«REDACTED»",
        text,
    )
    # 4. Bearer tokens
    text = re.sub(
        r"(?i)\b(Bearer\s+)[A-Za-z0-9\-_=]{16,}\b",
        r"\g<1>«REDACTED»",
        text,
    )
    # 5. Connection strings with passwords
    text = re.sub(
        r"://([^:\s\"']+):([^@\s\"']+)@",
        r"://\1:«REDACTED»@",
        text,
    )
    return text




# ---------------------------------------------------------------------------
# Branded client report
# ---------------------------------------------------------------------------

REPORT_CSS = """
.page { max-width: 1040px; margin: 0 auto; padding: 0 32px 72px; }

.cover {
  background: var(--er-surface);
  border-bottom: 1px solid var(--er-border);
  position: relative;
  overflow: hidden;
}
.cover::after {
  /* single hairline red signal along the cover edge */
  content: ""; position: absolute; left: 0; bottom: -1px; width: 96px; height: 2px;
  background: var(--er-red);
}
.cover-inner { max-width: 1040px; margin: 0 auto; padding: 28px 32px 36px; }
.cover-top { display: flex; justify-content: space-between; align-items: center; gap: 24px; flex-wrap: wrap; }
.classification {
  font-family: var(--font-display); text-transform: uppercase; letter-spacing: 0.18em;
  font-size: 10.5px; color: var(--er-text-dim);
  padding: 6px 12px 5px; box-shadow: inset 0 0 0 1px var(--er-border);
}
.cover-main {
  display: grid; grid-template-columns: minmax(0, 1.6fr) minmax(260px, 1fr);
  gap: 40px; margin-top: 56px; align-items: end;
}
.cover h1 {
  margin: 10px 0 6px;
  font-family: var(--font-display); font-weight: 600;
  font-size: 40px; line-height: 1.05; letter-spacing: 0.04em; text-transform: uppercase;
  color: var(--er-silver-hi);
}
.cover .client { font-size: 20px; color: var(--er-silver); margin: 0 0 28px; }
.meta { display: grid; grid-template-columns: 130px 1fr; gap: 8px 16px; margin: 0; font-size: 13.5px; }
.meta dt {
  font-family: var(--font-display); text-transform: uppercase; letter-spacing: 0.14em;
  font-size: 10.5px; color: var(--er-text-faint); padding-top: 3px;
}
.meta dd { margin: 0; color: var(--er-text); word-break: break-word; }
.meta dd code { font-size: 12.5px; color: var(--er-silver-mid); }

.posture {
  background: var(--er-bg); border: 1px solid var(--er-border); padding: 22px 24px 20px;
}
.posture .score {
  font-family: var(--font-display); font-weight: 600; font-size: 64px; line-height: 1;
  color: var(--er-silver-hi); margin: 10px 0 4px; letter-spacing: 0.02em;
}
.posture .score small { font-size: 18px; color: var(--er-text-faint); margin-left: 6px; letter-spacing: 0.08em; }
.posture .band {
  font-family: var(--font-display); text-transform: uppercase; letter-spacing: 0.16em;
  font-size: 13px; color: var(--er-silver); margin-bottom: 14px;
}
.posture .formula { font-size: 11.5px; color: var(--er-text-faint); margin-top: 12px; line-height: 1.5; }

.sev-strip { display: grid; grid-template-columns: repeat(5, 1fr); gap: 1px; margin-top: 32px; background: var(--er-border); border: 1px solid var(--er-border); }
.sev-cell { background: var(--er-bg); padding: 12px 16px; }
.sev-cell .v { font-family: var(--font-display); font-size: 26px; font-weight: 600; line-height: 1.1; color: var(--er-silver); }
.sev-cell.hot .v { color: var(--er-red); }
.sev-cell .k { display: flex; align-items: center; gap: 8px; font-family: var(--font-display); text-transform: uppercase; letter-spacing: 0.14em; font-size: 10px; color: var(--er-text-dim); }
.sev-cell .k i { width: 7px; height: 7px; transform: rotate(45deg); display: inline-block; }

.summary { font-size: 16px; line-height: 1.7; color: var(--er-text); max-width: 780px; margin: 0 0 24px; }
.summary code { font-size: 13px; color: var(--er-silver-mid); }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; }
.tile { background: var(--er-surface); border: 1px solid var(--er-border); padding: 16px 18px; }
.tile .v { font-family: var(--font-display); font-size: 30px; font-weight: 600; line-height: 1.1; color: var(--er-silver-hi); }
.tile .v.hot { color: var(--er-red); }
.tile .v small { font-size: 15px; color: var(--er-text-faint); }
.tile .k { font-size: 12px; color: var(--er-text-dim); margin-top: 4px; }

.dist { margin: 0 0 18px; }
.dist-legend { display: flex; gap: 18px; flex-wrap: wrap; margin-top: 8px; font-size: 12px; color: var(--er-text-dim); }

.engine-block { margin-top: 26px; }
.engine-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; margin-bottom: 10px; }
.engine-head h3 { margin: 0; }
.engine-head .role { font-size: 12.5px; color: var(--er-text-dim); }
.empty {
  padding: 14px 16px; border: 1px dashed var(--er-border); color: var(--er-text-faint);
  font-size: 13px; background: transparent;
}
.finding-title { color: var(--er-text); }

.finding-card {
  background: var(--er-surface); border: 1px solid var(--er-border);
  border-left: 2px solid var(--er-red);
  padding: 22px 24px; margin-top: 18px;
}
.finding-card header { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 14px; }
.finding-card h3 { margin: 0; font-size: 16px; color: var(--er-silver-hi); text-transform: none; letter-spacing: 0.02em; font-family: var(--font-display); }
.kv { display: grid; grid-template-columns: 110px 1fr; gap: 6px 14px; margin: 16px 0 6px; font-size: 13px; }
.kv dt { font-family: var(--font-display); text-transform: uppercase; letter-spacing: 0.14em; font-size: 10px; color: var(--er-text-faint); padding-top: 3px; }
.kv dd { margin: 0; }
.kv dd code { font-size: 12px; color: var(--er-silver-mid); word-break: break-all; }
.label {
  font-family: var(--font-display); text-transform: uppercase; letter-spacing: 0.16em;
  font-size: 10.5px; color: var(--er-text-dim); margin: 20px 0 8px;
}
.evidence { border: 1px solid var(--er-border); background: var(--er-bg); margin-top: 10px; }
.evidence-head {
  display: flex; flex-wrap: wrap; gap: 6px 18px; padding: 8px 12px;
  border-bottom: 1px solid var(--er-border);
  font-family: var(--font-mono); font-size: 11.5px; color: var(--er-text-dim);
}
.evidence-head b { color: var(--er-silver); font-weight: 500; }
.evidence-hash { padding: 8px 12px 0; font-family: var(--font-mono); font-size: 11px; color: var(--er-text-faint); word-break: break-all; }
pre {
  margin: 0; padding: 12px; font-size: 12px; line-height: 1.55;
  color: var(--er-silver-mid); white-space: pre-wrap; word-break: break-word;
}
.remediation { border-left: 2px solid var(--er-silver-lo); padding: 4px 0 4px 14px; color: var(--er-text); }

.priorities { list-style: none; margin: 0; padding: 0; counter-reset: pri; border-top: 1px solid var(--er-border); }
.priorities li {
  counter-increment: pri; display: grid; grid-template-columns: 44px 1fr; gap: 14px;
  padding: 14px 0; border-bottom: 1px solid var(--er-border);
}
.priorities li::before {
  content: counter(pri, decimal-leading-zero);
  font-family: var(--font-mono); font-size: 13px; color: var(--er-text-faint); padding-top: 2px;
}
.priorities .p-head { display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center; }
.priorities .p-title { font-weight: 600; color: var(--er-silver); }
.priorities .p-meta { font-size: 12px; color: var(--er-text-faint); margin-top: 4px; font-family: var(--font-mono); word-break: break-all; }
.priorities .p-action { margin-top: 6px; font-size: 13.5px; color: var(--er-text-dim); }

.transition { font-family: var(--font-mono); font-size: 12px; white-space: nowrap; color: var(--er-text-dim); }
.badge-proven { background: var(--er-red-glow); color: var(--er-red); box-shadow: inset 0 0 0 1px var(--er-red); }

.receipt { border: 1px solid var(--er-border); background: var(--er-surface); margin-top: 18px; }
.receipt-head {
  display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px;
  padding: 16px 20px; border-bottom: 1px solid var(--er-border);
}
.receipt-title { display: flex; flex-direction: column; gap: 4px; }
.receipt-title .t { color: var(--er-silver-hi); font-weight: 600; }
.chain { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; padding: 14px 20px 4px; }
.chain .arrow { width: 22px; height: 1px; background: var(--er-text-faint); position: relative; }
.chain .arrow::after {
  content: ""; position: absolute; right: 0; top: -3px; width: 6px; height: 6px;
  border-top: 1px solid var(--er-text-faint); border-right: 1px solid var(--er-text-faint); transform: rotate(45deg);
}
.receipt-body { padding: 12px 20px 20px; }
.receipt-body .evidence { margin-top: 12px; }
.receipt-note { font-size: 12.5px; color: var(--er-text-dim); padding: 0 20px; }

.report-footer {
  margin-top: 64px; padding-top: 18px; border-top: 1px solid var(--er-border);
  display: flex; justify-content: space-between; flex-wrap: wrap; gap: 12px;
  font-size: 12px; color: var(--er-text-faint);
}
.report-footer code { font-size: 11.5px; }

/* Markdown fallback body (render_html). */
.md h1 { font-family: var(--font-display); text-transform: uppercase; letter-spacing: 0.06em; color: var(--er-silver-hi); }
.md h2 { font-family: var(--font-display); text-transform: uppercase; letter-spacing: 0.14em; font-size: 19px; color: var(--er-silver); border-bottom: 1px solid var(--er-border); padding-bottom: 10px; margin-top: 48px; }
.md h4 { color: var(--er-silver-mid); }
.md table { border: 1px solid var(--er-border); background: var(--er-surface); margin: 16px 0; }
.md pre { background: var(--er-bg); border: 1px solid var(--er-border); }
.md code { color: var(--er-silver-mid); }
.md hr { border: none; border-top: 1px solid var(--er-border); margin: 32px 0; }

@media screen and (max-width: 760px) {
  .page, .cover-inner { padding-left: 18px; padding-right: 18px; }
  .cover-main { grid-template-columns: 1fr; margin-top: 36px; }
  .cover h1 { font-size: 30px; }
  .sev-strip { grid-template-columns: repeat(3, 1fr); }
  .meta, .kv { grid-template-columns: 1fr; }
}

/* ---------- Print / PDF: light, high-contrast, page-break safe ---------- */
@page { size: A4; margin: 16mm 14mm 18mm; }
@media print {
  :root {
    --er-bg: #FFFFFF; --er-surface: #FFFFFF; --er-surface-2: #F1F2F4;
    --er-border: #C9CDD2; --er-text: #111316; --er-text-dim: #3C4148; --er-text-faint: #5E646C;
    --er-silver-hi: #0B0C0E; --er-silver: #16181C; --er-silver-mid: #1F2227; --er-silver-lo: #4A4F57;
    --sev-medium: #C99A00; --sev-info: #5B616B;
  }
  body { font-size: 10pt; background: #fff; }
  * { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .page { max-width: none; padding: 0; }
  /* The cover stays a dark plate: the silver emblem is invisible on white. */
  .cover {
    --er-surface: #0B0C0E; --er-bg: #131519; --er-border: #2C3037;
    --er-text: #ECEDEE; --er-text-dim: #A8AEB5; --er-text-faint: #7A8088;
    --er-silver-hi: #FFFFFF; --er-silver: #E8E8E8; --er-silver-mid: #D4D4D4; --er-silver-lo: #B8B8B8;
    --sev-medium: #F5C542; --sev-info: #6B7280;
    background: #0B0C0E; color: #ECEDEE;
    break-after: page; page-break-after: always;
  }
  .cover-inner { max-width: none; padding: 10mm 10mm 12mm; }
  .cover-main { grid-template-columns: 1.5fr 1fr; margin-top: 30mm; }
  .section { margin-top: 10mm; }
  .section-head, h3, .engine-head, .label { break-after: avoid; page-break-after: avoid; }
  tr, .tile, .evidence, .priorities li, .receipt-head, .chain, .sev-strip { break-inside: avoid; page-break-inside: avoid; }
  .receipt { break-inside: avoid; page-break-inside: avoid; }
  .finding-card { break-inside: auto; }
  .cover { min-height: 262mm; }
  .tiles { grid-template-columns: repeat(5, 1fr); }
  .table-wrap { overflow: visible; }
  thead { display: table-header-group; }
  pre { font-size: 8.5pt; }
  .gauge span { transform: none; }
}
"""


def _t(value: object) -> str:
    """Redact then escape a dynamic value for HTML output."""
    return esc(redact_secrets(str(value)))


def _json_block(data: Any) -> str:
    text = json.dumps(data, indent=2, sort_keys=True, default=str)
    return f"<pre>{_t(text)}</pre>"


_OUTCOME_TO_STATUS = {"fixed": "fixed", "still_vulnerable": "reproduced"}


def retest_receipts(finding: Any) -> list[Any]:
    """Hardening-delta evidence records, in the order the retests appended them."""
    receipt = _gen().retest_receipt(finding)
    return [receipt] if receipt is not None else []


def verification_state(finding: Any) -> str:
    """'proven', 'reproducible', or 'unverified' — driven only by the latest real receipt."""
    receipts = retest_receipts(finding)
    if not receipts:
        return "unverified"
    latest = receipts[-1]
    outcome = str((latest.payload or {}).get("outcome", "")).lower()
    status = enum_value(finding.status)
    if latest.verified is True and outcome == "fixed" and status == "fixed":
        return "proven"
    if latest.verified is True and outcome == "still_vulnerable" and status == "reproduced":
        return "reproducible"
    return "unverified"


def _verification_badge(state: str) -> str:
    if state == "proven":
        return '<span class="badge badge-proven">Fix proven</span>'
    if state == "reproducible":
        return '<span class="badge badge-reproduced">Still reproducible</span>'
    return '<span class="badge badge-unverified">Unverified</span>'


def _status_chain(finding: Any) -> list[str]:
    receipts = retest_receipts(finding)
    chain: list[str] = []
    for ev in receipts:
        payload = ev.payload or {}
        prev = str(payload.get("previous_status") or "").lower()
        if not chain and prev:
            chain.append(prev)
        outcome = str(payload.get("outcome") or "").lower()
        chain.append(_OUTCOME_TO_STATUS.get(outcome, outcome or "unknown"))
    if not chain:
        chain = ["open", enum_value(finding.status)]
    return chain


def _evidence_block(ev: Any, *, receipt: bool = False) -> str:
    integrity = "verified: true" if ev.verified else "verified: false"
    head = (
        f'<span>evidence <b>{_t(ev.evidence_id)}</b></span>'
        f'<span>kind <b>{_t(ev.kind)}</b></span>'
        f'<span>engine <b>{_t(enum_value(ev.engine))}</b></span>'
        f'<span><b>{integrity}</b></span>'
    )
    hash_line = f'<div class="evidence-hash">hash {_t(ev.hash)}</div>' if ev.hash else ""
    if receipt:
        body = _json_block({
            "evidence_id": ev.evidence_id,
            "kind": ev.kind,
            "engine": enum_value(ev.engine),
            "verified": bool(ev.verified),
            "payload": ev.payload or {},
        })
    else:
        body = _json_block(ev.payload) if ev.payload else '<pre class="faint">no payload recorded</pre>'
    return f'<div class="evidence"><div class="evidence-head">{head}</div>{hash_line}{body}</div>'


def _cover_verification_rows(ctx: dict[str, Any]) -> str:
    """Header-block rows: precision stats, posture score, AI-mode attestation,
    honesty line. Reads precision_stats / campaign_summary keys when present."""
    rows: list[str] = []
    stats = ctx.get("precision_stats")
    if isinstance(stats, dict):
        rows.append(
            "<dt>Verification</dt><dd>"
            f"{int(stats.get('confirmed', 0))} confirmed / "
            f"{int(stats.get('needs_review', 0))} needs review / "
            f"{int(stats.get('suspected_fp', 0))} suspected FP</dd>"
        )
    summary = ctx.get("campaign_summary")
    if isinstance(summary, dict) and summary.get("posture_score") is not None:
        rows.append(f"<dt>Posture score</dt><dd class=\"num\">{_t(summary['posture_score'])}</dd>")
    tiers = ctx.get("tier_counts")
    if isinstance(tiers, dict):
        rows.append(
            "<dt>Evidence tiers</dt><dd>"
            f"{int(tiers.get('dynamically_verified', 0))} dynamically verified / "
            f"{int(tiers.get('code_review_confirmed', 0))} code-review confirmed / "
            f"{int(tiers.get('candidate', 0))} unverified candidates (not shipped)</dd>"
        )
    if not ctx.get("campaign_summary"):
        rows.append(
            "<dt>Attestation</dt><dd class=\"warn\">missing run record — internal use "
            "only; verification and coverage cannot be proven</dd>"
        )
    posture_detail = _gen().posture_breakdown(ctx.get("active_severity_counts", {})) if ctx.get("posture_score") is not None else ""
    if posture_detail:
        rows.append(f"<dt>Posture penalty</dt><dd>{_t(posture_detail)}</dd>")
    if isinstance(summary, dict) and summary.get("guardiant_mode"):
        rows.append(f"<dt>AI-mode attestation</dt><dd>Guardiant ran in <code>{_t(summary['guardiant_mode'])}</code> mode</dd>")
    verify = summary.get("verify") if isinstance(summary, dict) else None
    if isinstance(verify, dict) and verify.get("backend"):
        rows.append(f"<dt>AI verification</dt><dd>backend <code>{_t(verify['backend'])}</code></dd>")
    elif isinstance(verify, dict) and verify.get("skipped"):
        rows.append(
            "<dt>AI verification</dt><dd>verify stage skipped — "
            f"{_t(verify.get('reason', 'no backend configured'))}</dd>"
        )
    rows.append(
        "<dt>Accuracy</dt><dd>measured, not asserted — see the Trust Center "
        "published alongside this report.</dd>"
    )
    return "".join(rows)


def _verify_meta_rows(finding: Any) -> str:
    """Verification status + confidence + backend and evidence-hash rows for a
    finding card (empty string when the finding was never verified)."""
    g = _gen()
    rows: list[str] = []
    ver = g.verification_info(finding)
    if ver:
        conf = ver.get("confidence")
        conf_str = f"{float(conf):.2f}" if isinstance(conf, (int, float)) else "n/a"
        rows.append(
            "<dt>AI verification</dt><dd>"
            f'<span class="badge badge-unverified">{_t(ver.get("status", "unknown"))}</span> '
            f"confidence <span class=\"num\">{_t(conf_str)}</span> &middot; "
            f"backend <code>{_t(ver.get('backend', 'n/a'))}</code></dd>"
        )
    h = g._first_evidence_hash(finding)
    if h:
        rows.append(f"<dt>Evidence hash</dt><dd><code>sha256:{_t(g.hash_prefix(h))}</code></dd>")
    return "".join(rows)


def _repro_guidance(finding: Any) -> str:
    """Reproduction guidance block: source-&gt;sink taint steps when a taint
    path exists, generic verify steps otherwise."""
    g = _gen()
    steps = g.repro_steps(finding)
    items = "".join(f"<li>{_t(s)}</li>" for s in steps if not s.endswith(":"))
    intro = _t(steps[0]) if steps and steps[0].endswith(":") else ""
    return (
        f'<div class="label">Reproduction guidance</div>'
        f'<p class="muted">{intro}</p><ol class="repro-steps">{items}</ol>'
    )


def _fix_guidance(finding: Any, remediation: str, summary: Any) -> str:
    """Fix guidance: remediation text plus Guardiant fixPatches from the
    campaign summary when passed through."""
    g = _gen()
    out = f'<div class="label">Remediation</div><div class="remediation">{_t(remediation)}</div>'
    patches = g.fix_patches_for(finding, summary)
    if patches:
        blocks = "".join(f"<pre>{_t(p)}</pre>" for p in patches)
        out += f'<div class="label">Suggested fix patches</div>{blocks}'
    return out


def _section(index: int, title: str, inner: str, anchor: str) -> str:
    return (
        f'<section class="section" id="{anchor}">'
        f'<div class="section-head"><span class="section-index">{index:02d}</span><h2>{esc(title)}</h2></div>'
        f"{inner}</section>"
    )


def _findings_table(findings: list[Any]) -> str:
    rows = []
    for f in findings:
        affected = ", ".join(f.affected) if f.affected else "N/A"
        rows.append(
            "<tr>"
            f'<td><span class="id">{_t(f.finding_id)}</span></td>'
            f'<td class="finding-title">{_t(f.title)}</td>'
            f"<td>{severity_badge(enum_value(f.severity))}</td>"
            f"<td>{status_badge(enum_value(f.status))}</td>"
            f"<td><code>{_t(affected)}</code></td>"
            "</tr>"
        )
    return (
        '<div class="table-wrap"><table>'
        "<thead><tr><th>ID</th><th>Finding</th><th>Severity</th><th>Status</th><th>Affected</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></div>"
    )


def render_report_html(ctx: dict[str, Any], title: str = "Security Assessment Report") -> str:
    """Render the branded assessment report from the generator's campaign context."""
    campaign_id: str = ctx["campaign_id"]
    findings: list[Any] = ctx["findings"]
    sev: dict[str, int] = ctx["severity_counts"]
    engine_counts: dict[str, int] = ctx["engine_counts"]
    status_counts: dict[str, int] = ctx["status_counts"]
    roles: dict[str, str] = ctx.get("engine_roles", {})
    all_engines: list[str] = list(ctx.get("all_engines", []))
    remediation: dict[str, str] = ctx.get("remediation", {})

    total = len(findings)
    score = ctx.get("posture_score")
    band = posture_band(score) if score is not None else "Unknown / not measured"
    score_label = str(score) if score is not None else "&mdash;"
    engines = all_engines + sorted(e for e in engine_counts if e not in all_engines)
    exercised = sum(1 for e in engines if engine_counts.get(e, 0) > 0)

    n_fixed = status_counts.get("fixed", 0)
    n_repro = status_counts.get("reproduced", 0)
    n_untested = total - n_fixed - n_repro
    states = {f.finding_id: verification_state(f) for f in findings}
    n_proven = sum(1 for s in states.values() if s == "proven")
    retest_note = ctx.get("retest_note")

    # ---- Cover -------------------------------------------------------------
    gauge = "".join(
        f'<span class="{"on" if i * 5 < score else ""}"></span>' for i in range(20)
    ) if score is not None else ""
    sev_cells = "".join(
        f'<div class="sev-cell{" hot" if s == "critical" and sev.get(s, 0) else ""}">'
        f'<div class="v num">{sev.get(s, 0)}</div>'
        f'<div class="k"><i style="background:var(--sev-{s})"></i>{"Informational" if s == "info" else s.title()}</div></div>'
        for s in SEVERITIES
    )
    cover = f"""
<header class="cover"><div class="cover-inner">
  <div class="cover-top">{lockup("Security Assessment")}<div class="classification">Confidential &middot; Prepared for {_t(ctx["client"])}</div></div>
  <div class="cover-main">
    <div>
      <div class="eyebrow">Continuous AI security testing</div>
      <h1>Security Assessment Report</h1>
      <p class="client">{_t(ctx["client"])}</p>
      <dl class="meta">
        <dt>Target</dt><dd><code>{_t(ctx["target"])}</code></dd>
        <dt>Assessment date</dt><dd class="num">{_t(ctx["date"])}</dd>
        <dt>Scope</dt><dd>{_t(ctx["scope"])}</dd>
        <dt>Campaign ID</dt><dd><code>{_t(campaign_id)}</code></dd>
        {_cover_verification_rows(ctx)}
      </dl>
    </div>
    <div class="posture">
      <div class="eyebrow">Posture score</div>
      <div class="score num">{score_label}<small>/ 100</small></div>
      <div class="band">{esc(band)}</div>
      <div class="gauge" aria-hidden="true">{gauge}</div>
      <div class="formula">100 minus active customer-eligible findings; only completed same-target fixed receipts clear penalties. Unknown means no measured posture.</div>
    </div>
  </div>
  <div class="sev-strip">{sev_cells}</div>
</div></header>"""

    # ---- 01 Executive summary ---------------------------------------------
    if total:
        sev_phrase = ", ".join(
            f"{sev.get(s, 0)} {'informational' if s == 'info' else s}" for s in SEVERITIES
        )
        found = f"recorded <strong>{total}</strong> finding{'s' if total != 1 else ''} ({sev_phrase})"
    else:
        found = "recorded no customer-eligible findings; this does not establish a clean target"
    if retest_note:
        retest_phrase = f" {_t(retest_note)}"
    else:
        retest_phrase = (
            f" Retesting: {n_fixed} fixed ({n_proven} backed by a verified replay receipt), "
            f"{n_repro} still reproducible on replay, {n_untested} not yet retested."
        )
    crit = [f for f in findings if enum_value(f.severity) == "critical"]
    priority = (
        f" Highest priority: <strong>{_t(crit[0].title)}</strong>." if crit else ""
    )
    summary = (
        f'<p class="summary">Automated campaign <code>{_t(campaign_id)}</code> has customer-eligible evidence from '
        f"{exercised} engines against <code>{_t(ctx['target'])}</code> and {found}."
        f"{retest_phrase}{priority}</p>"
    )
    tiles = f"""
<div class="tiles">
  <div class="tile"><div class="v num">{total}</div><div class="k">Findings recorded</div></div>
  <div class="tile"><div class="v num{" hot" if sev.get("critical", 0) else ""}">{sev.get("critical", 0)}</div><div class="k">Critical severity</div></div>
  <div class="tile"><div class="v num">{n_proven}</div><div class="k">Fixes verified by retest</div></div>
  <div class="tile"><div class="v num">{n_repro}</div><div class="k">Still reproducible</div></div>
  <div class="tile"><div class="v num">{exercised}<small> / {len(engines)}</small></div><div class="k">Engines with findings</div></div>
</div>"""
    exec_section = _section(1, "Executive Summary", summary + tiles, "summary")

    # ---- 02 Severity breakdown --------------------------------------------
    bar = "".join(
        f'<span class="s-{s}" style="width:{(sev.get(s, 0) / total * 100) if total else 0:.2f}%"></span>'
        for s in SEVERITIES
    )
    sev_rows = "".join(
        "<tr>"
        f"<td>{severity_badge(s)}</td>"
        f'<td class="n num">{sev.get(s, 0)}</td>'
        f'<td class="n num">{(sev.get(s, 0) / total * 100) if total else 0:.0f}%</td>'
        f'<td><span class="meter"><i class="m-{s}" style="width:{(sev.get(s, 0) / total * 100) if total else 0:.2f}%"></i></span></td>'
        "</tr>"
        for s in SEVERITIES
    )
    sev_table = (
        f'<div class="dist"><div class="sev-bar" aria-hidden="true">{bar}</div></div>'
        '<div class="table-wrap"><table>'
        '<thead><tr><th>Severity</th><th class="n">Findings</th><th class="n">Share</th><th>Distribution</th></tr></thead>'
        f'<tbody>{sev_rows}<tr><td><strong>Total</strong></td><td class="n num"><strong>{total}</strong></td><td class="n num">{"100%" if total else "0%"}</td><td></td></tr></tbody>'
        "</table></div>"
    )
    sev_section = _section(2, "Severity Breakdown", sev_table, "severity")

    # ---- 03 Engine coverage -----------------------------------------------
    eng_rows = []
    for e in engines:
        count = engine_counts.get(e, 0)
        e_findings = [f for f in findings if enum_value(f.engine) == e]
        top = severity_badge(enum_value(e_findings[0].severity)) if e_findings else '<span class="faint">&mdash;</span>'
        count_cell = f'<span class="num">{count}</span>' if count else '<span class="faint">no shipped findings; execution not inferred</span>'
        eng_rows.append(
            "<tr>"
            f'<td><strong>{esc(e.capitalize())}</strong></td>'
            f'<td class="muted">{esc(roles.get(e, "custom engine"))}</td>'
            f"<td>{count_cell}</td><td>{top}</td>"
            "</tr>"
        )
    eng_table = (
        '<div class="table-wrap"><table>'
        "<thead><tr><th>Engine</th><th>Role</th><th>Findings</th><th>Highest severity</th></tr></thead>"
        f"<tbody>{''.join(eng_rows)}</tbody></table></div>"
    )
    eng_section = _section(3, "Engine Coverage", eng_table, "engines")

    # ---- 03b Security posture (non-vulnerability) -------------------------
    # Policy/posture metrics describe a control's configuration, not an observed
    # target vulnerability, so they are surfaced apart from the findings.
    posture_findings: list[Any] = ctx.get("posture_findings", [])
    posture_section = ""
    if posture_findings:
        p_rows = "".join(
            "<tr>"
            f"<td>{esc(enum_value(f.engine).capitalize())}</td>"
            f"<td>{_t(f.title)}</td>"
            f'<td>{_t(str((f.context or {}).get("posture_headline") or f.title))}</td>'
            "</tr>"
            for f in posture_findings
        )
        p_table = (
            '<p class="muted">Control-posture metrics computed without contacting the target. '
            "These are <strong>not</strong> target vulnerabilities and are excluded from the "
            "finding counts and severity totals.</p>"
            '<div class="table-wrap"><table>'
            "<thead><tr><th>Engine</th><th>Metric</th><th>Detail</th></tr></thead>"
            f"<tbody>{p_rows}</tbody></table></div>"
        )
        posture_section = _section(3, "Security Posture (Non-Vulnerability)", p_table, "posture")

    # ---- 04 Findings by engine --------------------------------------------
    blocks = []
    for e in engines:
        e_findings = [f for f in findings if enum_value(f.engine) == e]
        count = len(e_findings)
        head = (
            f'<div class="engine-head"><h3>{esc(e.capitalize())}</h3>'
            f'<span class="role">{esc(roles.get(e, "custom engine"))} &middot; '
            f'<span class="num">{count}</span> finding{"s" if count != 1 else ""}</span></div>'
        )
        body = _findings_table(e_findings) if e_findings else '<div class="empty">No findings recorded by this engine in this campaign.</div>'
        blocks.append(f'<div class="engine-block">{head}{body}</div>')
    findings_section = _section(4, "Findings by Engine", "".join(blocks), "findings")

    # ---- 05 Critical deep-dives -------------------------------------------
    if crit:
        cards = []
        for f in crit:
            affected = ", ".join(f.affected) if f.affected else "N/A"
            evidence = [ev for ev in sorted(f.evidence, key=lambda e: e.evidence_id) if ev.kind != "hardening_delta"]
            ev_html = "".join(_evidence_block(ev) for ev in evidence) or '<div class="empty">No raw evidence artifacts attached to this finding.</div>'
            ctx_html = ""
            if f.context:
                ctx_html = f'<div class="label">Context</div><div class="evidence">{_json_block(f.context)}</div>'
            cards.append(f"""
<article class="finding-card">
  <header>{severity_badge("critical")}<span class="id">{_t(f.finding_id)}</span><h3>{_t(f.title)}</h3></header>
  <dl class="kv">
    <dt>Engine</dt><dd>{esc(enum_value(f.engine).capitalize())}</dd>
    <dt>Status</dt><dd>{status_badge(enum_value(f.status))}</dd>
    <dt>Affected</dt><dd><code>{_t(affected)}</code></dd>
    {_verify_meta_rows(f)}
  </dl>
  <div class="label">Description</div><p>{_t(f.description)}</p>
  {_repro_guidance(f)}
  <div class="label">Reproduction &amp; evidence</div>{ev_html}
  {ctx_html}
  {_fix_guidance(f, remediation.get(f.finding_id, ""), ctx.get("campaign_summary"))}
</article>""")
        crit_inner = "".join(cards)
    else:
        crit_inner = '<div class="empty">No critical findings have customer-eligible evidence; this is not a claim that no vulnerabilities exist.</div>'
    crit_section = _section(5, "Critical Findings", crit_inner, "critical")

    # ---- 05a Not shipped — unverified candidates / suspected false positives --
    suspected_findings: list[Any] = list(
        ctx.get("candidates") or ctx.get("suspected_findings") or []
    )
    not_shipped_section = ""
    if ctx.get("include_diagnostics") and suspected_findings:
        def _ns_conf(f: Any) -> str:
            ver = _gen().verification_info(f) or {}
            return _t(ver.get("confidence") if ver.get("confidence") is not None else "n/a")

        def _ns_basis(f: Any) -> str:
            ver = _gen().verification_info(f) or {}
            status = str(ver.get("status") or "unverified")
            return _t(f"static/unverified; {status}")

        ns_rows = "".join(
            "<tr>"
            f'<td><span class="id">{_t(f.finding_id)}</span></td>'
            f'<td class="finding-title">{_t(f.title)}</td>'
            f"<td>{severity_badge(enum_value(f.severity))}</td>"
            f"<td>{esc(enum_value(f.engine))}</td>"
            f"<td>{_ns_basis(f)}</td>"
            f"<td>{esc(_ns_conf(f))}</td>"
            "</tr>"
            for f in suspected_findings
        )
        ns_inner = (
            f'<p class="muted">{len(suspected_findings)} detected candidate(s) rest on '
            "static analysis alone, or were judged likely false positives by the "
            "verification layer. <strong>Not shipped</strong> as findings — excluded "
            "from the finding totals, posture score and remediation priorities; "
            "listed for transparency only.</p>"
            '<div class="table-wrap"><table>'
            "<thead><tr><th>ID</th><th>Title</th><th>Severity</th><th>Engine</th><th>Basis</th><th>Confidence</th></tr></thead>"
            f"<tbody>{ns_rows}</tbody></table></div>"
        )
        not_shipped_section = _section(5, "Not Shipped (Unverified Candidates)", ns_inner, "not-shipped")

    # ---- 06 Remediation priorities ----------------------------------------
    if findings:
        items = []
        for f in findings:
            affected = ", ".join(f.affected) if f.affected else "N/A"
            items.append(
                "<li><div>"
                f'<div class="p-head">{severity_badge(enum_value(f.severity))}<span class="p-title">{_t(f.title)}</span></div>'
                f'<div class="p-meta">{_t(f.finding_id)} &middot; {_t(affected)}</div>'
                f'<div class="p-action">{_t(remediation.get(f.finding_id, ""))}</div>'
                "</div></li>"
            )
        pri_inner = f'<ol class="priorities">{"".join(items)}</ol>'
    else:
        pri_inner = '<div class="empty">No customer-verified remediation items are available; this does not establish a clean target.</div>'
    pri_section = _section(6, "Remediation Priorities", pri_inner, "remediation")

    # ---- 07 Fix verification ----------------------------------------------
    retested = [f for f in findings if enum_value(f.status) in ("fixed", "reproduced")]
    ver_tiles = f"""
<div class="tiles">
  <div class="tile"><div class="v num">{n_fixed}</div><div class="k">Fixed</div></div>
  <div class="tile"><div class="v num">{n_proven}</div><div class="k">Fix proven by verified receipt</div></div>
  <div class="tile"><div class="v num">{n_repro}</div><div class="k">Still vulnerable</div></div>
  <div class="tile"><div class="v num">{n_untested}</div><div class="k">Untested</div></div>
</div>"""
    if retest_note:
        ver_tiles = f'<p class="summary retest-note">{_t(retest_note)}</p>'
    if retested and not retest_note:
        ver_rows = "".join(
            "<tr>"
            f'<td><span class="id">{_t(f.finding_id)}</span><br><span class="finding-title">{_t(f.title)}</span></td>'
            f"<td>{esc(enum_value(f.engine))}</td>"
            f'<td><span class="transition">{" &rarr; ".join(esc(s) for s in _status_chain(f))}</span></td>'
            f"<td>{status_badge(enum_value(f.status))}</td>"
            f"<td>{_verification_badge(states[f.finding_id])}</td>"
            "</tr>"
            for f in retested
        )
        ver_table = (
            '<h3>Verification table</h3><div class="table-wrap"><table>'
            "<thead><tr><th>Finding</th><th>Engine</th><th>Lifecycle</th><th>Status</th><th>Verification</th></tr></thead>"
            f"<tbody>{ver_rows}</tbody></table></div>"
        )
    elif not retest_note:
        ver_table = '<h3>Verification table</h3><div class="empty">No findings have been retested.</div>'
    else:
        ver_table = ""

    receipt_cards = []
    # Proven fixes lead; otherwise keep severity order (sorted() is stable).
    for f in sorted(findings, key=lambda f: states[f.finding_id] != "proven"):
        receipts = retest_receipts(f)
        if not receipts:
            continue
        state = states[f.finding_id]
        chain = _status_chain(f)
        chain_html = '<span class="arrow"></span>'.join(status_badge(s) for s in chain)
        stamp = '<div class="stamp">Verified fix &middot; replay retest</div>' if state == "proven" else _verification_badge(state)
        receipt_cards.append(f"""
<div class="receipt">
  <div class="receipt-head">
    <div class="receipt-title"><span class="id">{_t(f.finding_id)} &middot; {esc(enum_value(f.engine))}</span><span class="t">{_t(f.title)}</span></div>
    {stamp}
  </div>
  <div class="chain">{chain_html}</div>
  <div class="receipt-body">{"".join(_evidence_block(ev, receipt=True) for ev in receipts)}</div>
</div>""")
    if receipt_cards and not retest_note:
        receipts_html = (
            '<h3>Retest receipts</h3>'
            '<p class="muted">Each receipt is the hardening-delta record written when the original exploit input was '
            "replayed through the same engine against the patched target. It is reproduced here verbatim.</p>"
            + "".join(receipt_cards)
        )
    elif not retest_note:
        receipts_html = '<h3>Retest receipts</h3><div class="empty">No retest receipts recorded for this campaign.</div>'
    else:
        receipts_html = ""
    ver_section = _section(7, "Fix Verification & Retest", ver_tiles + ver_table + receipts_html, "verification")

    footer = (
        '<footer class="report-footer">'
        f"<span>Generated by Epimetheus Red from campaign <code>{_t(campaign_id)}</code>. "
        "All values derive from recorded findings and evidence.</span>"
        f'<span class="num">{_t(ctx["date"])}</span></footer>'
    )

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="color-scheme" content="dark light">
  <title>{esc(title)}</title>
  <style>{BASE_CSS}{REPORT_CSS}</style>
</head>
<body>
{cover}
<main class="page">
{exec_section}
{sev_section}
{eng_section}
{posture_section}
{findings_section}
{crit_section}
{not_shipped_section}
{pri_section}
{ver_section}
{footer}
</main>
</body>
</html>
"""
    return inject_logo(page)


def render_html(markdown_content: str, title: str = "Security Assessment Report") -> str:
    """Render markdown report content inside the branded, printable shell."""
    safe_markdown = redact_secrets(markdown_content)
    body_content = redact_secrets(markdown_to_html(safe_markdown))

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="color-scheme" content="dark light">
  <title>{html.escape(title)}</title>
  <style>{BASE_CSS}{REPORT_CSS}</style>
</head>
<body>
<header class="cover"><div class="cover-inner"><div class="cover-top">{lockup("Security Assessment")}</div></div></header>
<main class="page md">
{body_content}
</main>
</body>
</html>
"""
    return inject_logo(page)
