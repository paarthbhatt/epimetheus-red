> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

SURFACE - DASHBOARD v2: COMPREHENSIVE OPERATOR CONSOLE (build on shipped UI2)

Read first: gtm/_objectives/UI-MASTER-BRIEF.md, gtm/DESIGN-SYSTEM.md, brand/epimetheus-logo.png.
Files to edit: platform/app/web/{index.html, app.js, styles.css}. Also add read-only
API routes in platform/app/routes/findings.py where noted (engagements + finding detail).

WHY: the current dashboard has only 4 tabs (Overview, Findings, Graph, Regression) and
under-uses the backend. Rich data exists but is NOT surfaced. Make it comprehensive and
feature-rich WITHOUT slop - every widget must bind to REAL data from the API, no fake charts.

BACKEND DATA ALREADY AVAILABLE (wire these, don't invent):
- GET /findings, GET /findings/{id}, GET /findings/{id}/chain (attack path per finding)
- GET /campaigns, POST /campaigns (run), POST /campaigns/compare, POST /campaigns/retest
- POST /findings/{id}/retest, POST /findings/{id}/status
- GET /graph (nodes+edges), GET /campaigns/{id}/report, GET/POST /campaigns/{id}/trust-center
- store.py has list_engagements/get_engagement/save_engagement and list_campaigns - ADD two
  read-only routes: GET /engagements and GET /engagements/{id} that call those store fns.

NEW / EXPANDED VIEWS (tabs) - all bound to real data:
1. Overview - keep posture gauge + severity cards + engine tiles; ADD: findings-by-engine
   bar, status breakdown (open/reproduced/fixed) donut, last-campaign timestamp, quick-run.
2. Findings - keep table; ADD: full-text filter, severity+engine+status facets, click-row
   detail drawer showing description, affected[], evidence[] (with verified badge + hash),
   context (model/prompt/tool/policy), and the finding's attack chain (/findings/{id}/chain).
   Per-row retest button + status change; live status pill updates.
3. Attack Graph - keep; ADD: node-kind legend, relation labels on edges, click node to
   filter findings that touch it, severity-colored nodes.
4. Engagements (NEW tab) - table from GET /engagements: client, target, posture, verdict,
   report/trust links, retest delta. Click -> engagement detail.
5. Regression/Compare - keep; ADD: baseline/candidate campaign pickers (from /campaigns),
   render resolved/new/persisted/severity-regressions + posture delta, verdict banner.
6. Reports (NEW) - list campaigns with links to open the branded report + trust-center HTML.

HARD RULES:
- Vanilla JS + fetch only (match existing app.js pattern: api(method,path,body); API="").
  No React/build step for the dashboard - it is served static by FastAPI at /static.
- Every number/chart traces to a real API response. NO random/placeholder data, NO fake
  sparklines. Empty state must say "run a campaign" not show fake bars.
- Charts: hand-rolled SVG or a tiny lib via CDN is OK, but data must be real.
- Keep dark-primary, red (#E8232A) as the ONLY accent, chamfered panels, Chakra Petch
  display / Inter body / JetBrains mono - consistent with DESIGN-SYSTEM.md and shipped UI2.
- prefers-reduced-motion honored. Keyboard accessible tabs. No emoji icons (inline SVG).
- node --check app/web/app.js must pass. Do NOT break existing 69 passing tests; if you
  add /engagements routes, add a test in tests/test_engagements.py that seeds an engagement
  and asserts the route returns it.

RUNTIME: you are on the claude runtime. Do NOT use kilocode. Commit to a NEW branch
feat/dashboard-v2 and report the branch + commit hash + a one-paragraph summary of every
new view and which API each binds to. Do NOT push to master.
