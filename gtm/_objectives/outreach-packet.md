> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

TASK - Build the outreach-ready packet that turns our verified findings into first-meeting bookings.

CONTEXT
The validation reports (gtm/VALIDATION-REPORT*.md) all say the #1 move is: land ONE external design partner.
We have real, reproduced vulns in public OSS agent/MCP projects (gtm/external-validation/ — Office-Word-MCP
already done; a batch of 3+ more is being produced in parallel under gtm/external-validation/<repo>/).
Your job: package these into cold-outreach assets a founder can send THIS WEEK to book discovery calls.

HARD RULES
- Hermes/JUSTWORK runtime (analysis/writing — no code). NO fabricated metrics, NO fake customers, NO invented case studies.
- Every claim traceable to a real artifact in gtm/external-validation/ or the platform. If a finding isn't verified yet, don't cite it.
- Honest framing: we are pre-revenue, this is a real finding in real code — lead with the finding, not with hype.

DELIVERABLES (write to gtm/outreach/):
1. teaser-onepager.md — a 1-page "we found and VERIFIED a live vuln in <project>, and proved the fix holds" leave-behind. Real finding, redacted enough to be shareable, ending in a soft CTA. One version per verified finding (or a template + the Office-Word one filled in).
2. target-shortlist.md — 5 specific targets drawn from gtm/02-icp-targets.md (real sourced companies: Mem0, Keycard, AgentMail, Vespper, Agentcard, etc.). For EACH: who to contact (role), the specific hook (ideally a finding in THEIR stack or an adjacent OSS tool they depend on), and a 2-line reason they fit the ICP.
3. cold-email-templates.md — 3 short, non-salesy email/DM templates: (a) "we found something in your OSS project", (b) "we assessed a tool in your stack", (c) warm-intro-via-shared-finding. Each <120 words, specific, founder-voice, no marketing fluff. Include a follow-up line.
4. discovery-call-script.md — a 20-minute first-call structure: what to ASK (pain discovery, not pitch), the "can we run Epimetheus against your app" ask, and what a design-partner yes looks like.

STYLE: founder-to-founder, technical, specific. The reader is a security/eng lead at a seed-stage AI startup. No "revolutionary", no emoji, no fake urgency. The finding does the talking.

DELIVERABLE: branch feat/outreach-packet, no push to master. Final comment: list files created + which verified findings each references.
