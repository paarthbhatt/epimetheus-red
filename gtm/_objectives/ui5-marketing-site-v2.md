> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

SURFACE - MARKETING SITE v2: MATCH $30M-FUNDED COMPETITOR QUALITY

Read first: gtm/_objectives/UI-MASTER-BRIEF.md, gtm/DESIGN-SYSTEM.md, brand/epimetheus-logo.png,
gtm/content/moat-usp-onepager.md, gtm/content/demo-teardown.md.
Build ON the existing site: gtm/site-app/ (Vite + React Three Fiber + Three.js WebGPU already set up).
Keep the WebGPU faceted-helmet hero that already works; EXPAND the site into a full multi-page experience.

GOAL: bring our site to the level of Mindgard ($30M), Lakera (Check Point), Escape ($18M),
HiddenLayer, Prisma AIRS. Below is a teardown of exactly what makes theirs worth the funding.
Adopt these PATTERNS (not their copy) and ground every claim in OUR real product + research.

WHAT THE COMPETITORS DO (adopt the pattern, use OUR real data):
1. VERB-DRIVEN LIFECYCLE as the spine. Ours (from VISION.md): Discover -> Attack -> Verify -> Prove
   -> Watch (regression). Mirror how Escape shows a numbered loop (Discover/Test/Validate/Remediate/
   Automate/Comply) and Mindgard shows Discover/Recon/Attack/Defend with a screenshot per stage.
2. HARD PROOF NUMBERS, sourced. Competitors lead with "150+ vulns disclosed, 10x faster, 3900%
   coverage, 393% ROI, <50ms latency." OURS must be HONEST and real: 5 engines, 47-pattern attack
   catalog, the demo-teardown finding (injection->tool->data attack path), verified fix-retest loop,
   69 passing tests. DO NOT fabricate customer counts, ARR, or funding. Where we lack a metric, use
   a capability statement, not a fake number.
3. REAL VULNERABILITY RESEARCH as credibility. Mindgard/Escape headline disclosed CVEs. We have the
   demo teardown (gtm/content/demo-teardown.md) - feature it as a "Research/Disclosures" style card.
4. ANNOTATED PRODUCT SCREENSHOTS. Show the actual dashboard + report + trust center (they live in
   platform/app/web and platform/app/report). Render/screenshot-style mockups of real UI, labeled.
5. Single dominant CTA repeated throughout: "Book an Assessment" (our service-first GTM).
6. Recognition/《standards》band: OWASP LLM Top 10, MITRE ATLAS, NIST AI RMF alignment (only claim
   frameworks we actually map to - see attack catalog; if unsure, say "aligned to OWASP LLM Top 10").

PAGES TO BUILD (multi-page, client-side routed within the Vite app, or separate HTML - your call,
but keep it ONE deployable site under gtm/site/ build output):
- Home (hero + lifecycle + proof band + engines + research teaser + CTA) - expand existing
- Platform (the 5 engines: Guardiant/code, Entropy/prompt-injection, Atreides/MCP-authz,
  Agentyc/runtime-replay, Leviathan/red-team - one section each, what it finds, grounded in the
  real adapters in platform/app/adapters/)
- How it works (the Attack->Reproduce->Fix->Retest->Prove loop, the security graph - use the REAL
  attack path from demo-teardown: injection -> system prompt -> model -> refund tool -> accounts DB)
- Research / Disclosures (the demo teardown as the flagship writeup + placeholder for future)
- Pricing / Assessment (service-first: baseline assessment offer from gtm/03-sales-acquisition.md)
- About (mission, founder-led, honest stage - do NOT invent team size or customers)

MODERN TECH (Sept 2026, already partly in the site-app - use the installed ~/.claude/skills
threejs-* + webgpu skills): Three.js r180+ WebGPU + TSL with WebGL2 fallback, React Three Fiber +
Drei, GSAP ScrollTrigger + Lenis smooth scroll, Framer Motion / motion for page + element
transitions, view transitions, scroll-driven CSS animations, container queries. Tasteful, not
gratuitous - 3D frames the story, never decorates.

HARD RULES (NO AI SLOP):
- Dark-primary, red (#E8232A) as the ONLY accent, chamfered panels, Chakra Petch display / Inter /
  JetBrains mono - per DESIGN-SYSTEM.md. Consistent with the shipped dashboard + report.
- NO fabricated metrics, customers, testimonials, funding, or logos we do not have. Honesty is the
  brand (we are a security company). A real capability beats a fake stat.
- No generic purple SaaS gradients, no glassmorphism-everywhere, no emoji icons (inline SVG only),
  no lorem ipsum. Every word is real product copy grounded in the repo docs.
- Accessible: keyboard nav, prefers-reduced-motion disables heavy motion + 3D, semantic headings,
  alt text, color contrast AA. Lighthouse perf: lazy-load Three.js, code-split routes, target LCP
  < 2.5s on the built site.
- `npm run build` MUST succeed. Provide/keep scripts/verify.mjs and ensure it passes (WebGL2
  fallback, no console errors). Self-host fonts (already done).

RUNTIME: you are on the claude runtime (Claude Pro). Do NOT use kilocode. Commit to a NEW branch
feat/marketing-site-v2 and report: branch + commit hash, every page built, which real repo
doc/metric each section is grounded in, and the build + verify output. Do NOT push to master.
