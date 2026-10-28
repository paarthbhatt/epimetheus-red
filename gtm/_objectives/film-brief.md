> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

TASK - PRODUCT FILM for Epimetheus Red

Load and FOLLOW the product-film skill at ~/.claude/skills/product-film/SKILL.md (workflow,
non-negotiables, quality floor, traps). Build a showreel-grade product film in Remotion, in
code, that looks like Epimetheus Red made it.

CONTEXT / SOURCE OF TRUTH (read these first, in the umbrella repo /home/batman/company/intel/epimetheus-red):
- brand/epimetheus-logo.png  - the faceted warrior-helmet logo (silver/gunmetal + one red flame #E8232A)
- gtm/DESIGN-SYSTEM.md        - palette, type (Chakra Petch display, Inter, JetBrains Mono), chamfer motifs, dark-primary, anti-slop rules
- gtm/site-app/               - the LIVE marketing site (Vite/React/R3F). REUSE its real components, tokens, colors, and the site.css/styles.css design tokens. The film must match the shipped site (live at https://epimetheus-red.vercel.app).
- gtm/content/moat-usp-onepager.md, gtm/content/demo-teardown.md - real product story + the attack path
- VISION.md - the one-liner and the 7 questions

WHAT THE PRODUCT ACTUALLY IS (honest claims only - this is a security company; NO fabricated metrics, customers, funding, logos, or testimonials):
- Continuous security testing for AI apps & autonomous agents.
- 5 engines: Guardiant (code), Entropy (prompt-injection), Atreides (MCP authz), Agentyc (runtime replay), Leviathan (red-team).
- The differentiator: the verified fix->retest loop ("we prove your fix actually closed the path") and the connected evidence graph (injection -> system-prompt -> model -> refund-tool -> accounts-DB).
- Real demo proof: the SupportBot teardown (400/401 on replay after fix).

FILM SPEC:
- Format: a ~30-40s launch/promo film, 1920x1080, 30fps, MP4 (H.264) + a poster frame. Silent-friendly (captioned), but cut to an implied beat grid; if you add music it must be royalty-free/self-made - do NOT download copyrighted tracks.
- Story arc: (1) the problem - AI apps ship with the attack path already wired in; (2) Epimetheus continuously attacks; (3) the 5 engines; (4) the evidence graph lights up the attack path; (5) the fix -> verified retest ("proved"); (6) logo + one-liner + epimetheus-red.vercel.app CTA.
- Visual language: faceted-helmet motif, silver structure + single red signal, chamfered frames, the real type. Match the site exactly. No generic SaaS gradients, no stock glow/particles the site doesn't use.

TOOLCHAIN (all present): node v26, bun 1.4.2 (~/.bun/bin/bun - add to PATH: export PATH="$HOME/.bun/bin:$PATH"), uv, ffmpeg, python3. Remotion added by the skill; pin exact versions per the skill's monorepo traps. Keep all renders under out/<film>/v1, v2...

ACCEPTANCE (hard):
- Follow the skill's workflow. Where the skill says to interview the user, you have NO interactive user - make the best creative decision yourself from the brief and design system, write the decisions into videos/BRAND.md, and proceed. Be decisive and creative; do NOT stall waiting for input.
- Real final render exists: a playable .mp4 in out/ with correct duration/resolution, plus a poster PNG.
- Run the skill's scripts/verify.py on the deliverable and report the decoded checks (color range, duration, resolution) - the film must pass.
- No fabricated claims; every line traceable to the repo.
- Report the exact output file paths when done.

RUNTIME: you are ARTIFICER on the claude runtime (Opus 5.5). Do NOT use kilocode. Commit your work on a branch feat/product-film; do NOT push to master. Work in gtm/video/ or videos/ inside the repo.


SETUP HARDENING (added after a run stalled on an unobserved install):
- Run EVERY install/build/render command with an explicit timeout and non-interactive flags.
  e.g. `timeout 300 bun install`, `timeout 600 bunx remotion render ...`. Never leave a
  package install or render running unbounded/unobserved.
- Add bun to PATH first: export PATH="$HOME/.bun/bin:$PATH"
- If a network/install step fails, retry once with a timeout, then report the blocker in your
  final comment rather than hanging. Prefer `npm`/`bunx` non-interactive; pass --yes/--no-progress.
- Emit a progress line before each long step so the run is never mistaken for idle.
- Work incrementally and COMMIT to feat/product-film after each milestone (BRAND.md, scenes,
  first draft render) so progress survives any interruption.
