> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

BUILD — ONE-PAGE MARKETING SITE + SAMPLE REPORT LEAD MAGNET
===========================================================
Create the acquisition asset: a single-scroll marketing page + a polished
sample assessment report (HTML) you can send/generate for prospects.

CONTEXT: Epimetheus Red = continuous security testing for AI apps/agents,
service-first. Positioning line: "Epimetheus Red continuously attacks your AI
application and verifies that your fixes actually work." Solo founder. Write
to /home/batman/company/intel/epimetheus-red/gtm/site/ (index.html, assets/,
sample-report.html). Brand: minimal editorial (existing dashboard uses serif
display + JetBrains Mono + muted severity palette — reuse that visual language).

REQUIREMENTS:
1. index.html — one page, one message, one CTA. Sections: (a) hero with the
   positioning line, (b) "what it finds" — the 5 attack surfaces mapped to the
   5 engines (code / prompt-injection / agent-authz / runtime / adversarial),
   (c) "one graph, not five tools" — the unified finding+evidence graph
   differentiator, (d) "prove your fixes worked" — the repro→fix→retest loop,
   (e) social proof placeholder (case study slot, honest — mark as placeholder),
   (f) CTA "Get a security baseline" with a mailto/contact. No over-claims:
   say only what the platform does today. No emoji, no gradients, no hype.
2. sample-report.html — a fabricated-but-realistic assessment report using the
   demo-target's actual findings (hardcoded secret, prompt injection, BOLA,
   eval RCE, weak system prompt). Structure: exec summary, posture summary,
   findings table (severity, engine, status), one deep-dive finding with the
   injection payload + fix + retest=passed proof, remediation priorities. Mark
   clearly at top: "SAMPLE — illustrative".
3. assets/ — CSS only (same design system). No build tooling; plain static.
4. a11y: 4.5:1 contrast, focus rings, alt text, reduced-motion respect.

Return a ≤150-word summary + list of files written.