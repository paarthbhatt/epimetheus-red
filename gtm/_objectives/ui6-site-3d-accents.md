> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

SURFACE - MARKETING SITE 3D EXPANSION (enhance, never distract)

Read first: gtm/_objectives/UI-MASTER-BRIEF.md, gtm/DESIGN-SYSTEM.md, gtm/COMPETITOR-TEARDOWN.md,
brand/epimetheus-logo.png. Build ON the APPROVED site at gtm/site-app/ (branch base = master
@ tag site-v2-approved). The 7-page site is DONE and user-approved. This task ADDS 3D only.

USER INTENT (verbatim): "some more 3d-stuff" + "subtle 3d accents on other webpages" — they
"completely love the website, best they've ever seen." So: ENHANCE, NEVER DISTRACT. Do NOT
redesign layout, copy, or the approved Home structure. Additive polish only.

CURRENTLY: only Home renders a 3D stage (faceted-helmet WebGPU hero). The other 6 pages are
static (verify.mjs shows stage=-). Add tasteful, page-specific 3D accents + deepen the hero.

DO:
1. HERO DEPTH (Home): enrich the existing faceted-helmet Stage — richer TSL material (subtle
   fresnel/iridescence on the silver facets), a restrained particle/ember field around the single
   red flame, parallax on pointer + scroll, and make the "ignite the red signal on scroll" moment
   more cinematic. Keep it the same helmet + same composition the user approved — deepen, don't
   replace.
2. SUBTLE PER-PAGE ACCENTS (reuse the existing Stage/R3F setup; each must be low-cost, ambient,
   behind or beside content, never blocking readability):
   - Platform: 5 slowly-orbiting faceted engine-shards (one per engine: Guardiant/Entropy/Atreides/
     Agentyc/Leviathan), dim, in the section background.
   - How-it-works: the REAL attack path (injection -> system prompt -> model -> refund tool ->
     accounts DB, from gtm/content/demo-teardown.md) as connected 3D nodes that light up in sequence
     on scroll. This is the money shot — the security graph made tangible.
   - Research: a dim, slowly-rotating faceted-helmet wireframe watermark behind the writeups.
   - Assessment: a single calm, slowly-pulsing red signal node near the CTA.
   - About: faceted ambient backdrop, very low intensity.

HARD RULES (this is the site the user LOVES — do not break the feel):
- Accents are AMBIENT and SUBTLE. Content readability and the approved layouts are sacred. If a 3D
  element competes with text, dial it down. Low opacity, slow motion, background layer.
- Reuse the existing Stage component + design tokens (dark base, red #E8232A ONLY accent, chamfer,
  Chakra Petch/Inter/JetBrains). No new color, no purple, no glassmorphism, no emoji.
- PERFORMANCE: lazy-load Three.js per route (dynamic import), keep each page's LCP < 2.5s (home
  currently 576ms, others 220-372ms — do NOT regress badly; secondary pages should stay well under
  1.5s LCP). Instanced geometry for the shards/particles. Cap DPR. Pause rAF when tab hidden /
  offscreen (IntersectionObserver).
- prefers-reduced-motion: disable ALL 3D + heavy motion, fall back to the current static pages.
- WebGPU with WebGL2 fallback MUST still work. scripts/verify.mjs MUST pass on all pages with no
  console errors; extend it to assert the new pages now show stage=webgl2/webgpu where accents were
  added, and that reduced-motion still yields a clean static render.
- npm run build MUST succeed. No fabricated data anywhere.

RUNTIME: claude runtime (Claude Pro). NOT kilocode. Work on a NEW branch feat/site-3d-accents
(base = current master). Commit there; do NOT push to master. If you approach a long run, commit
progress incrementally so nothing is lost. Report: branch + commit hash, per-page what accent was
added + its LCP from verify.mjs, the reduced-motion fallback behavior, and full build+verify output.
