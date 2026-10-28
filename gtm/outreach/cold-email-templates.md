> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

## Cold outreach templates

*Three short, non-salesy templates. Founder voice. Each under 120 words. No
"revolutionary", no emoji, no fake urgency — the finding does the talking. Every
factual claim traces to `gtm/external-validation/`. Swap the `{{bracketed}}` bits;
never send a template with a placeholder still in it.*

**Before you send:** confirm the recipient's current role (60-second lookup), and
only cite a finding that is actually verified in the repo. If it isn't reproduced,
don't reference it.

---

### Template A — "we found something in an OSS project like yours"

*Use for teams shipping an MCP/agent tool (Vespper, and any OSS-adjacent target).
The strongest opener: it's a real finding in adjacent public code.*

> **Subject:** path-traversal in a DOCX MCP server — reachable in yours?
>
> Hi {{name}},
>
> I do AI-agent security research. I just reproduced and fix-verified a HIGH
> path-traversal in Office-Word-MCP-Server (the popular open-source DOCX MCP): every
> document tool takes a caller-supplied filename with no directory confinement, so an
> agent steered by a poisoned doc can read or write files outside the workspace. I
> patched it and replayed the exploit to prove the fix holds.
>
> You ship a DOCX MCP server too — same tool class, same surface. Worth 20 minutes to
> see the reproduction and whether it reaches yours? Happy to send the write-up first.
>
> — {{sender}}

*Follow-up (day 4, if no reply):* "Quick bump — the reproduction is a single script
against a fresh clone, and the fix + retest are in the same repo. Want me to send it
over so you can judge for yourself?"

---

### Template B — "we assessed a tool in your stack"

*Use when the target depends on an OSS tool or ships an agent on sensitive data
(Mem0, AgentMail, Keycard, Agentcard). Lead with the shape of the risk, not a pitch.*

> **Subject:** the injection path I'd test against {{product}}
>
> Hi {{name}},
>
> {{product}} gives agents {{tool/memory/inbox/card}} access — which is exactly where
> prompt injection turns into a real action (a leaked file, a sent email, a spend). I
> just proved that class end-to-end on a public MCP server: found a path-traversal,
> reproduced it, patched it, and machine-verified the exploit no longer lands.
>
> I'm looking for one design partner to run the same find → fix → verify loop against
> a live app, free, in exchange for candid feedback. Would you be open to a 20-minute
> call to see if it's worth a real test?
>
> — {{sender}}

*Follow-up (day 4):* "Following up once — even if now's not the time, I'd value 10
minutes on where you think your agent's attack surface actually is."

---

### Template C — warm intro via a shared finding

*Use when you have a mutual connection or the target has publicly discussed agent
security. Anchor on the shared, verifiable artifact.*

> Hi {{name}} — {{mutual}} suggested I reach out.
>
> I run a small AI-agent security effort. Recent proof point: a reproduced,
> fix-verified path-traversal in a widely-used open-source MCP server (write-up here:
> {{link-or-attachment}}). The differentiator isn't the finding — it's that we replay
> the exploit against the patch and prove it's actually closed.
>
> Given {{their agent/tool surface}}, I think the same loop would surface something
> concrete for you. Pre-revenue and after one design partner, not a sale — open to 20
> minutes?
>
> — {{sender}}

*Follow-up (day 5):* "No rush — the write-up stands on its own if you'd rather read
first. Just let me know."

---

### Guardrails baked into every template

- Lead with the finding, not the company. Pre-revenue is stated, not hidden.
- Never claim a customer, a metric, or a case study we don't have.
- Only name a finding that is `target_verified` in `gtm/external-validation/`.
- One follow-up, then stop. No third touch, no fake urgency.
