> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

SURFACE - FIX: HOME "05 The moat" GRAPH NODE LABELS (clip + overlap)

Branch base: current master (site-3d-accents already merged). Marketing site is gtm/site-app/.
Build with npm run build; verify with node scripts/verify.mjs (must stay clean).

THE BUG (home page, section "05 The moat / One evidence graph", the graph visualization on the RIGHT side):
1. Node labels clip at the RIGHT edge of the viewport — e.g. "permission:account-auth", "endpoint:/account/{id}" get cut off.
2. Node labels clip at the LEFT edge too (opposite edge).
3. Node labels OVERLAP each other — text from adjacent nodes collides and becomes unreadable.

This graph is rendered by src/three/AttackGraph.jsx (a 3D/R3F node graph inside Stage.jsx), with node positions/labels from src/content.js. The 2D variant is src/site/AttackGraph2D.jsx (used on how-it-works). Fix whichever renders on the HOME "05 The moat" section — trace it: sections/Graph.jsx -> three/Stage.jsx -> AttackGraph.jsx.

REQUIRED OUTCOME:
- Every node label fully readable, none clipped at any viewport edge, none overlapping another label.
- The graph must fit inside its container/viewport at all common widths (1440, 1280, 1024, and mobile). Test by resizing.

HOW TO FIX (pick what fits the implementation, do not over-engineer):
- Reduce graph layout radius / scale so all nodes sit inside the safe frame with padding from every edge.
- Increase spacing between nodes so labels do not collide; if labels are long, allow shorter label forms or offset label anchor (left-anchor left-side nodes, right-anchor right-side nodes) so text grows inward, never off-edge.
- Add a margin/padding inset to the graph bounds; clamp node x/y so no node sits within ~120px of a viewport edge.
- If labels still collide, stagger label vertical offset or reduce label font size slightly (keep readable, >=11px).
- On narrow/mobile widths, the graph may simplify (fewer labels or a compact layout) — but must never clip or overlap.

CONSTRAINTS:
- Touch ONLY the graph visualization + its layout/label CSS. Do NOT change the left-column text (heading/lede/attack-path list) — that was just fixed.
- Reuse existing design tokens, colors, fonts. No new deps.
- prefers-reduced-motion must still render a clean static graph.
- WebGPU->WebGL2 fallback must still pass verify.mjs.
- Do NOT fabricate node data — use the real manifest nodes already in content.js (SupportBot reference target).
- Commit to branch feat/graph-label-fix. Do NOT push to master. Do NOT use kilocode.
- When done: comment the branch + commit hash and a one-line description of what caused the clipping/overlap and how you fixed it.
