> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

EPIMETHEUS RED - FLAGSHIP WEB EXPERIENCE MASTER BRIEF (Sept 2026)

Read with: gtm/DESIGN-SYSTEM.md and brand/epimetheus-logo.png. Every surface task references this.

MISSION
Build the most impressive, honest, informational single-page experience for Epimetheus Red - a continuous security testing platform for AI apps and agents. Award-tier (Awwwards SOTD / FWA level), NOT ai-slop. The 3D must earn its place and frame the story, never decorate.

STACK (latest, Sept 2026)
- Three.js r180+ with WebGPURenderer + TSL (Three Shading Language) as primary; WebGL2 automatic fallback via WebGPURenderer.
- React Three Fiber (R3F) + Drei for scene composition where a build step exists; plain Three.js + Vite otherwise.
- GSAP ScrollTrigger for scroll choreography; Framer Motion (motion) for DOM/UI transitions.
- Post-processing: bloom, chromatic aberration (restrained), film grain.
- Lenis for smooth scroll. Respect prefers-reduced-motion (kill/replace motion, static poster).

INSTALLED SKILLS (use them, in ~/.claude/skills): threejs-impl-webgpu, threejs-syntax-shaders, threejs-impl-react-three-fiber, threejs-impl-post-processing, threejs-impl-drei, threejs-core-*, webgpu-tsl skill. Load the relevant SKILL.md before writing 3D code - they carry current r180+ APIs so you do not hallucinate old syntax.

SIGNATURE 3D CONCEPT (the hero)
A faceted low-poly warrior-helmet form (echoes the logo) rendered in silver/gunmetal, dormant and calm. On scroll/interaction a single RED energy signal (#E8232A) ignites through it - "calm vigilance, sudden readiness." Use liquid-glass / fresnel / refraction TSL material (Codrops infinite-liquid-glass technique). Attack paths visualize as red traced lines flowing across a dark security graph. This is the brand thesis made visual: restraint punctuated by one red alert.

DESIGN LANGUAGE (from DESIGN-SYSTEM.md)
- Dark-primary theme (near-black #0A0B0D base). Logo is invisible on white - dark mode is THE mode.
- Red (#E8232A) is the EXCLUSIVE accent - one signal color, used sparingly for alert/action/live-attack. Silver/gunmetal neutrals for structure.
- Angular geometric display type echoing the logo's faceted E-glyphs; Inter for body; JetBrains Mono for findings/code/receipts.
- Chamfered/beveled corners and faceted motifs over soft drop-shadows. Sharp, engineered, military-precise.

HARD ANTI-SLOP RULES (reject if any appear)
- NO generic purple/blue SaaS gradients. NO glassmorphism-everywhere. NO emoji icons. NO stock-photo hero. NO centered-hero + 3-feature-cards + CTA template. NO lorem. NO fabricated metrics, logos, customers, testimonials, funding, or awards. NO "trusted by" logo walls of companies that are not customers.
- Every claim must be TRUE and traceable to VISION.md / real platform output / gtm research. Under-claim over over-claim.
- Performance is a feature: WebGPU with WebGL2 fallback, lazy/deferred 3D, <2.5s LCP target, 60fps desktop / graceful mobile, code-split the 3D bundle, prefers-reduced-motion honored.

CONTENT (all TRUE, from the built product)
- One-liner: "Continuously attacks your AI application and verifies that your fixes actually work."
- 5 engines: Guardiant (code), Entropy (prompt-injection defense), Leviathan (adversarial red-team), Agentyc (runtime replay), Atreides (MCP authorization).
- The loop: Discover -> Attack -> Reproduce -> Fix -> Retest -> Prove. Show the real verified retest receipt concept.
- Moat: connected, evidence-backed security graph (the real attack path: injection -> policy -> model -> tool:refund -> data:accounts-db).
- Positioning source: gtm/06-moat-usp.md, gtm/content/moat-usp-onepager.md.

DELIVERY / CONSTRAINTS PER TASK
- Return a working artifact (index.html + assets, or a Vite project that builds). State exact run command.
- Do NOT use kilocode. You are on the claude runtime.
- Commit to your own feature branch; do not touch other surfaces' files.
- If WebGPU unavailable in build/test env, verify WebGL2 fallback path loads without console errors.