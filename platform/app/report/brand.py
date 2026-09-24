"""Shared Epimetheus Red brand layer for client-facing HTML deliverables.

Used by the assessment report (app/report/html.py) and the Trust Center
(app/trust/center.py). Holds the design-system tokens (gtm/DESIGN-SYSTEM.md),
the inline logo, and the small HTML primitives both surfaces share.

The logo is embedded as a base64 data URI so every generated page stays a
single self-contained file. Pages reference it through the ``LOGO_TOKEN``
placeholder and call ``inject_logo`` as the LAST step, after secret/path
scrubbing, so the scrubbers never see (or mangle) the base64 payload.
"""
from __future__ import annotations

import base64
import html
import os
from functools import lru_cache
from pathlib import Path

# platform/app/report/brand.py -> repo root is three parents above app/
_DEFAULT_LOGO_PATH = Path(__file__).resolve().parents[3] / "brand" / "epimetheus-logo.png"

LOGO_TOKEN = "__ER_LOGO_DATA_URI__"

SEVERITIES: list[str] = ["critical", "high", "medium", "low", "info"]


@lru_cache(maxsize=1)
def logo_data_uri() -> str | None:
    """Return the brand logo as a data URI, or None when the asset is absent."""
    logo_path = Path(os.environ.get("EPIMETHEUS_LOGO_PATH") or _DEFAULT_LOGO_PATH)
    try:
        raw = logo_path.read_bytes()
    except OSError:
        return None
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


def inject_logo(page: str) -> str:
    """Swap the logo placeholder for the real data URI (or drop the image rule)."""
    uri = logo_data_uri()
    if uri is None:
        return page.replace(f'url("{LOGO_TOKEN}")', "none")
    return page.replace(LOGO_TOKEN, uri)


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def enum_value(value: object) -> str:
    return str(value.value if hasattr(value, "value") else value).lower()


def severity_badge(severity: str) -> str:
    sev = severity.lower()
    return f'<span class="badge badge-{esc(sev)}">{esc(sev.upper())}</span>'


def status_badge(status: str) -> str:
    st = status.lower()
    label = st.replace("_", " ")
    return f'<span class="badge badge-{esc(st)}">{esc(label)}</span>'


def lockup(label: str) -> str:
    """Logo lockup: cropped emblem + typeset wordmark + surface label."""
    return (
        '<div class="lockup">'
        '<span class="lockup-emblem" role="img" aria-label="Epimetheus Red emblem"></span>'
        '<span class="lockup-text">'
        '<span class="lockup-word">Epimetheus <b>Red</b></span>'
        f'<span class="lockup-label">{esc(label)}</span>'
        "</span></div>"
    )


# Posture score: same weights as app/web/app.js SEV_WEIGHT and the regression detector.
SEV_WEIGHT: dict[str, int] = {
    "critical": 15,
    "high": 8,
    "medium": 3,
    "low": 1,
    "info": 0,
}


def compute_posture(by_severity: dict[str, int]) -> int:
    penalty = 0
    for sev, count in by_severity.items():
        penalty += SEV_WEIGHT.get(sev, 0) * count
    return max(0, 100 - penalty)


def posture_band(score: int) -> str:
    if score >= 90:
        return "Excellent"
    if score >= 75:
        return "Good"
    if score >= 50:
        return "Fair"
    return "Needs Improvement"


# Design-system tokens and primitives shared by every client-facing page.
# Dark is the primary theme; each page adds its own print/light overrides.
BASE_CSS = f"""
:root {{
  --er-red: #E8232A;
  --er-red-deep: #D01118;
  --er-red-glow: rgba(232,35,42,0.15);
  --er-silver-hi: #FFFFFF;
  --er-silver: #E8E8E8;
  --er-silver-mid: #D4D4D4;
  --er-silver-lo: #B8B8B8;
  --er-bg: #0B0C0E;
  --er-surface: #131519;
  --er-surface-2: #1A1D22;
  --er-border: #262A31;
  --er-text: #ECEDEE;
  --er-text-dim: #9BA1A8;
  --er-text-faint: #5E646C;
  --sev-critical: #E8232A;
  --sev-high: #FF8C42;
  --sev-medium: #F5C542;
  --sev-low: #4A9EFF;
  --sev-info: #6B7280;
  --font-display: "Chakra Petch", "Space Grotesk", "Eurostile", "Bank Gothic", system-ui, sans-serif;
  --font-body: "Inter", system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace;
  --chamfer: 10px;
  --er-logo: url("{LOGO_TOKEN}");
}}
* {{ box-sizing: border-box; }}
html {{ -webkit-text-size-adjust: 100%; }}
body {{
  margin: 0;
  background: var(--er-bg);
  color: var(--er-text);
  font-family: var(--font-body);
  font-size: 15px;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}}
code, pre, .mono {{ font-family: var(--font-mono); }}
.num {{ font-variant-numeric: tabular-nums; }}
.chamfer {{
  clip-path: polygon(var(--chamfer) 0, 100% 0, 100% calc(100% - var(--chamfer)),
                     calc(100% - var(--chamfer)) 100%, 0 100%, 0 var(--chamfer));
}}

/* Logo lockup: the PNG carries wide transparent margins, so the emblem is
   cropped with background sizing and the wordmark is typeset alongside. */
.lockup {{ display: flex; align-items: center; gap: 14px; }}
.lockup-emblem {{
  width: 46px; height: 52px; flex: none;
  background-image: var(--er-logo);
  background-repeat: no-repeat;
  background-size: 252% auto;
  background-position: 50.5% 31.7%;
}}
.lockup-text {{ display: flex; flex-direction: column; line-height: 1.15; }}
.lockup-word {{
  font-family: var(--font-display);
  text-transform: uppercase;
  letter-spacing: 0.2em;
  font-size: 15px;
  font-weight: 600;
  color: var(--er-silver);
}}
.lockup-word b {{ color: var(--er-red); font-weight: 600; }}
.lockup-label {{
  font-family: var(--font-display);
  text-transform: uppercase;
  letter-spacing: 0.16em;
  font-size: 11px;
  color: var(--er-text-dim);
  margin-top: 3px;
}}

/* Section heads: numbered, angular, hairline rule. */
.section {{ margin-top: 56px; }}
.section-head {{
  display: flex; align-items: baseline; gap: 14px;
  border-bottom: 1px solid var(--er-border);
  padding-bottom: 10px; margin-bottom: 22px;
}}
.section-index {{
  font-family: var(--font-mono); font-size: 12px; color: var(--er-text-faint);
  letter-spacing: 0.08em;
}}
.section-head h2 {{
  margin: 0;
  font-family: var(--font-display);
  font-size: 19px; font-weight: 600;
  text-transform: uppercase; letter-spacing: 0.14em;
  color: var(--er-silver);
}}
h3 {{
  font-family: var(--font-display);
  font-size: 15px; font-weight: 600;
  text-transform: uppercase; letter-spacing: 0.1em;
  color: var(--er-silver-mid);
  margin: 30px 0 12px;
}}
.eyebrow {{
  font-family: var(--font-display);
  text-transform: uppercase; letter-spacing: 0.18em;
  font-size: 11px; color: var(--er-text-dim);
}}
.muted {{ color: var(--er-text-dim); }}
.faint {{ color: var(--er-text-faint); }}

/* Engineered tables: hairlines, uppercase heads, tabular numbers. */
.table-wrap {{ overflow-x: auto; border: 1px solid var(--er-border); background: var(--er-surface); }}
table {{ width: 100%; border-collapse: collapse; font-size: 13.5px; }}
th {{
  text-align: left; font-weight: 600;
  font-family: var(--font-display);
  text-transform: uppercase; letter-spacing: 0.12em; font-size: 10.5px;
  color: var(--er-text-dim);
  background: var(--er-surface-2);
  padding: 10px 14px;
  border-bottom: 1px solid var(--er-border);
  white-space: nowrap;
}}
td {{
  padding: 11px 14px;
  border-bottom: 1px solid var(--er-border);
  vertical-align: top;
  font-variant-numeric: tabular-nums;
}}
tbody tr:last-child td {{ border-bottom: none; }}
td code, .id {{
  font-family: var(--font-mono); font-size: 12px; color: var(--er-silver-mid);
  word-break: break-all;
}}
td.n, th.n {{ text-align: right; }}

/* Chamfered badges. Only CRITICAL carries the brand red. */
.badge {{
  display: inline-block;
  font-family: var(--font-display);
  font-size: 10.5px; font-weight: 600;
  letter-spacing: 0.12em; text-transform: uppercase;
  line-height: 1; padding: 5px 9px 4px;
  white-space: nowrap;
  clip-path: polygon(5px 0, 100% 0, 100% calc(100% - 5px), calc(100% - 5px) 100%, 0 100%, 0 5px);
  color: var(--er-bg);
  background: var(--er-silver-lo);
}}
.badge-critical {{ background: var(--sev-critical); color: #fff; }}
.badge-high {{ background: var(--sev-high); }}
.badge-medium {{ background: var(--sev-medium); }}
.badge-low {{ background: var(--sev-low); }}
.badge-info {{ background: var(--sev-info); color: #fff; }}
.badge-open {{ background: var(--er-surface-2); color: var(--er-text-dim); box-shadow: inset 0 0 0 1px var(--er-border); }}
.badge-reproduced {{ background: transparent; color: var(--sev-high); box-shadow: inset 0 0 0 1px var(--sev-high); }}
.badge-fixed {{ background: var(--er-silver); color: var(--er-bg); }}
.badge-rejected, .badge-false_positive {{ background: var(--er-surface-2); color: var(--er-text-faint); box-shadow: inset 0 0 0 1px var(--er-border); }}
.badge-unverified {{ background: transparent; color: var(--er-text-dim); box-shadow: inset 0 0 0 1px var(--er-border); }}

/* Severity distribution bar. */
.sev-bar {{ display: flex; height: 10px; background: var(--er-surface-2); overflow: hidden; }}
.sev-bar span {{ display: block; height: 100%; }}
.sev-bar .s-critical {{ background: var(--sev-critical); }}
.sev-bar .s-high {{ background: var(--sev-high); }}
.sev-bar .s-medium {{ background: var(--sev-medium); }}
.sev-bar .s-low {{ background: var(--sev-low); }}
.sev-bar .s-info {{ background: var(--sev-info); }}
.meter {{ display: block; height: 6px; background: var(--er-surface-2); min-width: 120px; }}
.meter i {{ display: block; height: 100%; }}
.m-critical {{ background: var(--sev-critical); }}
.m-high {{ background: var(--sev-high); }}
.m-medium {{ background: var(--sev-medium); }}
.m-low {{ background: var(--sev-low); }}
.m-info {{ background: var(--sev-info); }}

/* Posture segmented gauge (20 facets of 5 points). Silver, never red. */
.gauge {{ display: grid; grid-template-columns: repeat(20, 1fr); gap: 3px; height: 12px; }}
.gauge span {{ background: var(--er-surface-2); transform: skewX(-20deg); }}
.gauge span.on {{ background: var(--er-silver-mid); }}

/* Verified-fix stamp: the other sanctioned use of brand red. */
.stamp {{
  display: inline-flex; align-items: center; gap: 10px;
  font-family: var(--font-display);
  text-transform: uppercase; letter-spacing: 0.16em;
  font-size: 11.5px; font-weight: 700;
  color: var(--er-red);
  padding: 7px 14px 6px;
  box-shadow: inset 0 0 0 1.5px var(--er-red);
  background: var(--er-red-glow);
  clip-path: polygon(8px 0, 100% 0, 100% calc(100% - 8px), calc(100% - 8px) 100%, 0 100%, 0 8px);
}}
.stamp::before {{
  content: ""; width: 8px; height: 8px; background: var(--er-red);
  transform: rotate(45deg);
}}
"""
