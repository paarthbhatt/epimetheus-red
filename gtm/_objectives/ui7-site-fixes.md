> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

SURFACE - MARKETING SITE 3D + CONTENT FIX PASS (branch base: feat/site-3d-accents @ f76b1e6)

Read: gtm/DESIGN-SYSTEM.md, gtm/COMPETITOR-TEARDOWN.md, brand/epimetheus-logo.png. The 7-page site
is user-approved and LOVED. The 3D accents you just added are TOO SUBTLE (opacities 0.03-0.35 read
as invisible on dark). This pass makes them PERCEPTIBLE-but-tasteful and fixes 5 specific issues the
founder flagged. Work on branch feat/site-3d-accents, commit on top. Do NOT redesign layouts/copy
beyond what is listed. NOT kilocode. Claude runtime.

=== 1. ACCENT INTENSITY (global) ===
Bump every accent into the visible-but-ambient range - roughly 2-3x current. Dust/particles opacity
0.25-0.35 -> 0.5-0.65; helmet-watermark strength 0.035 -> ~0.12-0.18; attack-path lines 0.4 -> 0.6-0.75.
Add slow, alive motion (drift/rotate/pulse) so they read as living, not static. STILL ambient, behind
content, text readability sacred. prefers-reduced-motion still disables all 3D.

=== 2. HERO "FOOTBALL" BUG (Home, section 02 "The problem") ===
In the Problem section ("AI apps ship with the attack path already wired in" / "A SYSTEM PROMPT IS
CONFIGURATION"), the 3D shape renders as a smooth ovoid/football, NOT the faceted angular helmet used
in the hero above and the sections below. Make this accent geometry CONSISTENT with the faceted helmet
motif used elsewhere (same facetMaterial / low-poly angular helmet silhouette). No smooth spheres/ovoids.

=== 3. HOW-IT-WORKS attack-path stuck at top ===
The attack-path 3D chain animates on scroll but is pinned to the top section, so when the user scrolls
down to read the steps, the animation is out of view. FIX: either (a) make the attack-path canvas a
STICKY/pinned element that stays in the viewport while the user scrolls through the 5 attack-path steps
(injection -> system prompt -> model -> refund tool -> accounts DB) with each node lighting up as its
step scrolls into view (GSAP ScrollTrigger pin), OR (b) place the animated graph INLINE beside each
step so it's always visible. Prefer (a) - a pinned graph that progresses through the chain is the money
shot. It MUST be visible while reading the steps.

=== 4. RESEARCH page - drop the helmet hologram ===
The rotating helmet wireframe hologram looks "extra and unnecessary." REMOVE it. Replace with something
that fits a security-research/disclosures page: a subtle animated data/threat motif - e.g. a faint
scrolling field of monospace hex/CVE-style glyphs, OR a dim node-graph of connected finding dots
pulsing red, OR a slow scanline grid. Low intensity, ambient, on-brand (red accent, dark, chamfer).
Your call which - pick the most tasteful. NOT a helmet.

=== 5. ASSESSMENT pricing reframe ===
Current copy sells a fixed-price baseline (implied $2,500). Reframe pricing as a FOUNDING DESIGN-PARTNER
rate to avoid anchoring the brand as cheap:
- Headline the entry offer as "Founding Design-Partner Assessment - $2,500 (first 5 clients)".
- Show the standard prices anchored higher and visibly: Baseline Assessment $5,000; Full Engagement
  $10,000+ (quoted per scope). Make clear $2,500 is an intro rate for early design partners, not the
  permanent price. Keep the honest "we quote your real surface rather than print a number" line for
  beyond-baseline. Do NOT invent discounts/countdowns/fake scarcity beyond the honest "first 5 clients".

=== 6. ABOUT page - founder bio (Parth Bhatt, Founder & CEO) ===
Add a real founder section. Center him as FOUNDER & CEO of Epimetheus Red who personally built the 5
engines - NOT as a student/intern looking for work. Grounded, verifiable facts (from his portfolio
parth-xi.vercel.app):
- Name: Parth Bhatt. Title: Founder & CEO, Epimetheus Red. Based in New Delhi, India.
- Positioning: Security architect & AI-safety engineer who built the five engines that power the
  platform - Entropy (LLM firewall / prompt-injection), Guardiant (code/appsec), Atreides (agent/MCP
  authorization), Agentyc (runtime replay), and the red-team engine. Epimetheus Red productizes years
  of building autonomous security tooling into one continuous AI security platform.
- Credibility (real): 4x hackathon winner; Top 6% TryHackMe; cybersecurity experience at DRDO SAG
  (Defence R&D). Frame as founder-market fit ("has personally shipped the offensive + defensive tooling
  the platform is built on"), NOT "intern seeking roles."
- Link: portfolio parth-xi.vercel.app (label it "Founder's portfolio" or similar), and GitHub
  github.com/paarthbhatt.
- Tone: confident founder voice, honest about stage (early, founder-led), consistent with the site's
  restrained brand. Do NOT fabricate a team, funding, employee count, or customers. "Founder-led" is fine.

HARD RULES: reuse existing Stage/accent components + design tokens (dark, red #E8232A only, chamfer,
Chakra Petch/Inter/JetBrains). npm run build MUST pass. scripts/verify.mjs MUST pass all pages, no
console errors, WebGL2 fallback intact, reduced-motion clean. Keep LCP fast (<2.5s home, <1.5s others).
Commit on feat/site-3d-accents. Report: commit hash, each of the 6 fixes with what changed + file, and
build+verify output (LCP + stage per page).
