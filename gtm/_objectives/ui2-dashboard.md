> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

SURFACE 2 - PLATFORM DASHBOARD (operator UI)

Read first: gtm/_objectives/UI-MASTER-BRIEF.md, gtm/DESIGN-SYSTEM.md, brand/epimetheus-logo.png. Files: platform/app/web/{index.html, app.js, styles.css}. This is a served static UI (no build step) - keep it dependency-light; load Three.js via CDN/ESM import only for the ONE graph visual.

GOAL
Rebuild the dashboard into a premium, engineered operator console matching the design system. Keep ALL existing data wiring intact - it fetches real API data (/campaigns, /findings, posture score). Do not break the API contract or the computePosture weights (critical:15 high:8 medium:3 low:1) - they must stay consistent with the report and regression modules.

BUILD
- Dark-primary console. Red (#E8232A) reserved strictly for critical severity + live-attack state. Silver/gunmetal structure. Chamfered panels, angular display type, JetBrains Mono for findings.
- Views: Posture Overview (the score ring, honest empty-state when no campaign), Findings table (sortable by severity/engine, all 5 engines), Attack Graph (the ONE 3D moment: the security graph - nodes = component/tool/endpoint/data/policy/model, edges = causal relations, red traced attack path animates), Retest/Regression panel (fixed vs still-vulnerable, posture delta from /campaigns/compare).
- Micro-interactions: severity pulse on critical, smooth number counters, chamfer hover states. Tasteful, not noisy.

ANTI-SLOP: no emoji icons (use crisp SVG/geometric glyphs), no purple, no glassmorphism-everywhere, no fake data - render real API responses and a real honest empty state. prefers-reduced-motion honored.

PERF: the 3D graph lazy-inits only when its panel is visible; degrades to a clean 2D SVG graph if WebGL unavailable.

DELIVER: updated platform/app/web/{index.html,app.js,styles.css}, still served by the existing FastAPI static route, verified it loads against a live campaign DB with no console errors. Commit to feature branch feat/dashboard-ui. Do NOT use kilocode.