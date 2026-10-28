> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

## Discovery call script — 20 minutes

*First call structure for a security/eng lead at a seed-stage AI startup. The goal
is pain discovery and a design-partner yes — **not** a pitch. Talk less than half the
time. The verified finding (`gtm/external-validation/`) is a prop you show if asked,
not the opening.*

---

### Before the call (2 min prep, not on the clock)

- Know their product: what does their agent touch — files, tools, memory, a mailbox,
  money, a customer's data?
- Have the Office-Word-MCP write-up open to screen-share if they ask "show me."
- One sentence ready on what you are: "AI-agent security, pre-revenue, looking for
  one design partner." Say it once, don't repeat it.

---

### 0:00–2:00 — Frame, then get out of the way

- "Thanks for the time. I'll keep this to 20 minutes. I mostly want to understand how
  you think about your agent's attack surface — I'll show you what I've built only if
  it's relevant."
- Set the honest frame once: "I'm pre-revenue and after a first design partner, so
  this is genuinely a conversation, not a sale."

### 2:00–10:00 — Pain discovery (ASK, don't pitch)

Work down these, following their answers rather than the order:

1. "Walk me through what your agent can actually *do* — which tools, what data, what
   actions it can take without a human in the loop?"
2. "Where does untrusted input reach it? Documents, emails, web content, user
   messages, another agent?"
3. "Has anything ever surprised you — an unexpected tool call, a near-miss, an
   injected instruction that got partway?"
4. "When enterprise procurement (or an investor) asks about your AI security posture,
   what do you say today?"
5. "Who owns this internally? Is anyone testing the agent adversarially right now, or
   is it on the someday list?"
6. "If you found an injection path tomorrow, what's your process to fix it — and how
   would you know the fix actually closed it?"

*Listen for the trigger events from the ICP: procurement pressure, a recent
MCP/tool wiring, a near-miss, a fresh round, or scaling agents with nobody testing
them. Name the one you hear back to them.*

### 10:00–15:00 — Show the loop (only now, briefly)

- "Here's the kind of thing I find." Show the Office-Word-MCP finding: caller-supplied
  filename, no directory confinement, agent reads/writes files outside the workspace.
- Emphasize the differentiator, not the bug: "The finding is table stakes. What I
  actually care about is this —" show the retest flipping `still_vulnerable → fixed`.
  "I replay the exact exploit against the patch and prove it's closed. A finding you
  can't re-test is a finding you can't close."
- Be honest without prompting: "Our automated scanner actually missed this one —
  manual review caught it. I keep that written in the file. I'd rather you trust me
  than oversell."

### 15:00–18:00 — The ask

- "Would you let me run the same loop against one of your apps? I pick one repo plus a
  staging endpoint, run six attack classes, and hand you a written report with a
  reproduction for anything real — and the fix-verification retest built in."
- "It's free for a first design partner. All I want back is candid feedback and the
  ok to reference the *type* of work — never your data, never your name without your
  say-so."
- Then stop talking. Let them respond.

### 18:00–20:00 — Define the yes and close

- **What a design-partner yes looks like:** they name one app/repo, agree to a
  staging endpoint or a local scope, and give a rough window. Nail down the *next*
  concrete step, not a vague "let's do it."
- If it's a soft maybe: "Can I send you the full Office-Word write-up so you can judge
  the quality, and we pick this up next week?"
- If it's a no: "Understood — what would have to be true for this to be worth your
  time?" (That answer is worth as much as a yes.)

---

### What a real yes unblocks (say this only if they're in)

- A scoped baseline: 1 repo + 1 staging endpoint, 6 attack classes, written report
  with reproductions, and the fix-verification retest — the same motion documented in
  `gtm/03-sales-acquisition.md`.
- The first external finding on a *partner's* code (today's proof is public OSS, not a
  partner app) — the single highest-leverage thing this call exists to unlock.

---

### Don'ts

- Don't pitch features. Don't say "revolutionary" or "AI-native security platform."
- Don't claim customers, metrics, or case studies you don't have.
- Don't oversell the automated engines — the honest framing *is* the trust-builder.
- Don't leave without a named next step.
