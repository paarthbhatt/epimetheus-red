> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# Epimetheus Red — Design System (v1)

Source of truth for ALL user-facing surfaces: dashboard (platform/app/web),
marketing site (gtm/site), report template (platform/app/report/html.py),
trust center (platform/app/trust), and any future GUI. Derived from the official
logo at /home/batman/Downloads/epimetheus-logo.png.

## Brand essence
"Calm vigilance, sudden readiness." Mostly restrained monochrome punctuated by a
single alert-red signal — exactly how good security behaves: quiet until a threat
demands attention. Duality is the core principle: rigid faceted geometry (structure,
defense-in-depth) vs. one fluid red flame (threat, alert, action).

Mythology: Epimetheus = guardian/sentinel; the flame = Promethean fire (knowledge,
controlled risk). Visual = classical warrior profile built from low-poly facets.

## Palette

Red is the EXCLUSIVE accent — used ONLY for CTAs, alerts, active states, critical
severity, brand emphasis. Never decorate with it.

- --er-red:            #E8232A   /* primary flame red */
- --er-red-bright:     #F5333A   /* hover / top gradient */
- --er-red-deep:       #D01118   /* pressed / base gradient */
- --er-red-glow:       rgba(232,35,42,0.15)  /* focus rings, alert bg */

Structural neutrals (silver/gray = the foundation, from the emblem facets):
- --er-silver-hi:      #FFFFFF
- --er-silver:         #E8E8E8
- --er-silver-mid:     #D4D4D4
- --er-silver-lo:      #B8B8B8

DARK MODE IS THE PRIMARY THEME (the logo's facets + red flame read dramatically on
near-black; the vision-analysis explicitly recommends this):
- --er-bg:             #0B0C0E   /* near-black base */
- --er-surface:        #131519   /* cards / panels */
- --er-surface-2:      #1A1D22   /* raised / hover */
- --er-border:         #262A31   /* hairline dividers */
- --er-text:           #ECEDEE   /* primary text */
- --er-text-dim:       #9BA1A8   /* secondary text */
- --er-text-faint:     #5E646C   /* tertiary / metadata */

Severity scale (only critical uses brand red; others are their own hues so red stays
meaningful):
- critical: #E8232A   high: #FF8C42   medium: #F5C542   low: #4A9EFF   info: #6B7280

## Typography
- Display/wordmark: geometric sans, UPPERCASE, wide tracking (0.12–0.2em). Use for
  logo lockup, hero headline, section labels. Font: "Space Grotesk" or "Chakra Petch"
  (angular, echoes the faceted E glyphs); fallback system-ui.
- Body/UI: clean neutral sans — "Inter" — normal tracking.
- Mono (code, findings, receipts, JSON): "JetBrains Mono" / ui-monospace.

## Motifs
- Angular / faceted framing: clip-path polygons, chamfered corners (not rounded),
  hairline diagonal dividers. Reserve smooth curves for hero/expressive moments only.
- The flame is the only organic element — use sparingly as a focal beacon (loading,
  active campaign, alert state).
- Subtle low-poly texture allowed at very low opacity on hero surfaces; never behind
  data.

## Rules
1. Red is signal, not decoration. If everything is red, nothing is.
2. Dark mode primary; provide a legible light variant. Logo needs the reversed/dark
   version — on white it's nearly invisible (min-contrast rule).
3. Data legibility beats visual flair — never put texture/color behind tables/numbers.
4. Chamfered corners + hairline borders over drop-shadows for the "engineered" feel.
5. Every surface carries the logo lockup consistently (top-left, emblem + wordmark).
6. No AI-slop tells: no generic purple gradients, no glassmorphism blur everywhere,
   no emoji as icons, no lorem, no stock-y hero blobs. Restraint = premium.

## Surfaces to unify (UI overhaul scope)
- platform/app/web/{index.html,app.js,styles.css}  — the live dashboard
- gtm/site/{index.html,assets/style.css,sample-report.html}  — marketing + sample
- platform/app/report/html.py  — client report template
- platform/app/trust/center.py  — public trust center proof page
Logo asset: copy epimetheus-logo.png into each surface's assets + make an inline
SVG or reversed PNG for dark backgrounds.
