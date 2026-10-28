> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

SURFACE 1 - FLAGSHIP MARKETING SITE (the hero 3D experience)

Read first: gtm/_objectives/UI-MASTER-BRIEF.md, gtm/DESIGN-SYSTEM.md, brand/epimetheus-logo.png. Load ~/.claude/skills threejs-impl-webgpu, threejs-syntax-shaders, threejs-impl-react-three-fiber, threejs-impl-post-processing before writing 3D code.

GOAL
Rebuild gtm/site/ into an award-tier single-page scroll experience. This is THE flagship. Replace index.html + assets/style.css; keep sample-report.html link working (a separate surface team restyles it).

BUILD
- Vite + React Three Fiber + Drei + Three.js r180 WebGPURenderer (WebGL2 fallback) + GSAP ScrollTrigger + Lenis + motion. Output must `npm install && npm run build` clean into gtm/site/ (or a gtm/site-app/ that builds to gtm/site/dist).
- HERO: the faceted warrior-helmet form (echoes logo) in silver/gunmetal, dormant. Scroll ignites a single red (#E8232A) energy signal through it. Liquid-glass/fresnel TSL material.
- SCROLL NARRATIVE sections, each a real story beat (all TRUE, from UI-MASTER-BRIEF content):
  1. Hero + one-liner: "Continuously attacks your AI application and verifies your fixes actually work."
  2. The problem: AI apps ship with injectable prompts, over-permissioned tools, unauthenticated agent actions.
  3. The 5 engines (Guardiant/Entropy/Leviathan/Agentyc/Atreides) - each a faceted node that lights red on focus.
  4. The loop: Discover -> Attack -> Reproduce -> Fix -> Retest -> Prove - animated, with the real verified-retest receipt concept.
  5. The moat: the live attack-path graph (injection -> policy -> model -> tool:refund -> data:accounts-db) as animated red traced lines over a dark 3D graph.
  6. CTA: single confident action (book a security baseline). One CTA, no forms farm.
- Motion: GSAP pins/reveals tied to scroll; motion for DOM. prefers-reduced-motion -> static poster + no autoplay.

ANTI-SLOP (hard): dark-primary, red as the ONLY accent used sparingly, chamfered edges, angular display type. No purple gradients, no glassmorphism-everywhere, no emoji, no stock hero, no fabricated logos/metrics/testimonials/awards. Every number/claim traceable to the real product.

PERF: code-split 3D, lazy hero, <2.5s LCP target, 60fps desktop / graceful mobile, WebGPU->WebGL2 fallback verified no console errors.

DELIVER: working build + exact run/build command in a README. Commit to feature branch feat/site-flagship. Do NOT use kilocode.