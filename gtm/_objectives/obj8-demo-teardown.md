> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

CONTENT — PUBLIC DEMO TEARDOWN ("We attacked an AI support bot")
================================================================
Write a publishable technical teardown that walks ONE real finding from the
Epimetheus Red demo campaign through the full Attack -> Reproduce -> Fix ->
Retest -> Prove loop. This is the highest-ROI acquisition asset per the GTM
research: it proves the product works on a real (if planted) target and shows,
not tells.

CONTEXT:
- Product: Epimetheus Red, continuous security testing for AI apps/agents.
- Demo target: a deliberately vulnerable "SupportBot" LLM app at
  /home/batman/company/intel/epimetheus-red/demo-target/app.py with planted
  vulns: hardcoded API key, injectable prompt concat, BOLA on /account/{id},
  unguarded refund tool, eval() RCE on /calculate.
- A real campaign produces ~11 findings across guardiant/entropy/leviathan and
  now atreides/agentyc, wired into a security graph with a queryable attack path
  (e.g. injection -> policy:system-prompt -> governs -> model -> controls ->
  tool:refund -> accesses -> data:accounts-db).
- The retest loop replays a finding through its engine and marks it FIXED only
  when the exploit no longer fires.

DELIVERABLE: gtm/content/demo-teardown.md, a single polished long-form article.
Structure:
  1. Hook: why "we red-teamed our own AI support bot" matters (2 short paras).
  2. The target: what SupportBot is, its tools/endpoints (no fabricated infra).
  3. Pick ONE finding — the prompt-injection -> refund-tool attack path is best.
     Show the actual attack input, the actual leaked output, the graph path.
  4. Reproduce: show it is deterministic, not luck.
  5. Fix: show the concrete code change that closes it.
  6. Retest: show Epimetheus Red replaying the exploit and flipping the finding
     to FIXED with a hardening_delta proof. THIS is the money shot — "we don't
     just find it, we prove your fix works."
  7. Close: one paragraph + single CTA (book an AI security baseline).

HARD RULES:
- Use ONLY the real demo target, real vuln classes, and the real product loop.
  Do NOT invent customer names, metrics, or capabilities the platform lacks.
- Honest framing: SupportBot is a deliberately vulnerable demo, say so.
- Technical but readable; a CTO should finish it in 6-8 minutes.
- No marketing fluff, no "revolutionary/game-changing". Show the mechanics.
- Do NOT use kilocode. Return the file path when done.