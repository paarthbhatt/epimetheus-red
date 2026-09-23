"""HTML renderer for Epimetheus Red assessment reports.

Converts markdown assessment reports into clean, printable HTML documents
with minimal editorial styling inline (system fonts, severity color accents,
print stylesheet, zero external frameworks).
"""
from __future__ import annotations

import html
import re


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


def render_html(markdown_content: str, title: str = "Security Assessment Report") -> str:
    """Render markdown report content into a full printable HTML page."""
    safe_markdown = redact_secrets(markdown_content)
    body_content = redact_secrets(markdown_to_html(safe_markdown))

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)}</title>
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
    * {{
      box-sizing: border-box;
    }}
    body {{
      font-family: var(--font-family);
      color: var(--text-main);
      background-color: var(--bg-color);
      line-height: 1.6;
      margin: 0;
      padding: 2.5rem 1.5rem;
    }}
    .report-container {{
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
    h3 {{
      font-size: 1.18rem;
      margin-top: 1.6rem;
      margin-bottom: 0.6rem;
      color: #374151;
    }}
    h4 {{
      font-size: 1.02rem;
      margin-top: 1.2rem;
      margin-bottom: 0.4rem;
      color: #4b5563;
    }}
    p {{
      margin: 0.6rem 0;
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
    code {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
      background-color: var(--code-bg);
      padding: 0.15rem 0.35rem;
      border-radius: 4px;
      font-size: 0.88em;
      color: #111827;
    }}
    pre {{
      background-color: var(--code-bg);
      border: 1px solid var(--border-color);
      border-radius: 6px;
      padding: 1rem;
      overflow-x: auto;
      font-size: 0.88rem;
      line-height: 1.45;
    }}
    pre code {{
      background: none;
      padding: 0;
    }}
    ul, ol {{
      padding-left: 1.6rem;
      margin: 0.6rem 0;
    }}
    li {{
      margin-bottom: 0.3rem;
    }}
    hr {{
      border: none;
      border-top: 1px solid var(--border-color);
      margin: 2rem 0;
    }}
    .badge {{
      display: inline-block;
      padding: 0.15rem 0.5rem;
      font-size: 0.75rem;
      font-weight: 600;
      border-radius: 4px;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      line-height: 1.2;
    }}
    .badge-critical {{
      background-color: #fee2e2;
      color: #991b1b;
      border: 1px solid #f87171;
    }}
    .badge-high {{
      background-color: #ffedd5;
      color: #9a3412;
      border: 1px solid #fb923c;
    }}
    .badge-medium {{
      background-color: #fef9c3;
      color: #854d0e;
      border: 1px solid #facc15;
    }}
    .badge-low {{
      background-color: #dbeafe;
      color: #1e40af;
      border: 1px solid #60a5fa;
    }}
    .badge-info {{
      background-color: #f3f4f6;
      color: #374151;
      border: 1px solid #d1d5db;
    }}
    .badge-open {{
      background-color: #fee2e2;
      color: #991b1b;
    }}
    .badge-fixed {{
      background-color: #dcfce7;
      color: #166534;
    }}
    .badge-reproduced {{
      background-color: #fef3c7;
      color: #92400e;
    }}
    @media print {{
      body {{
        padding: 0;
        font-size: 10pt;
      }}
      .report-container {{
        max-width: 100%;
      }}
      h1, h2, h3 {{
        page-break-after: avoid;
      }}
      table, pre {{
        page-break-inside: avoid;
      }}
    }}
  </style>
</head>
<body>
  <div class="report-container">
{body_content}
  </div>
</body>
</html>
"""
