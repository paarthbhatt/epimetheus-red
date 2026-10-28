> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# Cold outreach — company-specific emails (round 1, 5 targets)

Each email is individually tailored: it names the company's actual product,
references their real launch/feature, and leads with a concern that is *specific
to what they ship* — not a generic pitch. Every factual claim traces to
`gtm/external-validation/`.

Rules that override everything:
- Send to the verified address when one exists; for pattern-guess addresses,
  verify with a tool (hunter.io / emailhippo / just send to the verified
  `founders@`/`support@` fallback) before sending. A bounce wastes your one shot.
- One follow-up at day 4, then stop. No third touch.
- Pre-revenue is stated. Never claim a customer, metric, or case study we don't have.
- 60-second pre-send check: confirm the person is still in that role today.

---

## Target 1 — Vespper (sharpest fit, send first)

**Send to:** `founders@vespper.com` (verified on vespper.com/about)
**Alt:** `topaz@vespper.com` (pattern — verify first; Topaz Turkenitz, CEO, co-founder, ex-Snyk)
**Why this person:** CEO + CTO both read founders@; ex-Snyk background = fluent in security.

**Subject:** a verified path-traversal in a DOCX MCP — reachable in yours?

Topaz,

I do AI-agent security research. I just reproduced and fix-verified a HIGH
path-traversal in Office-Word-MCP-Server — the popular open-source DOCX MCP.
Every document tool takes a caller-supplied filename with no directory
confinement, so an agent steered by a poisoned document can read or write
anywhere outside the workspace. I patched it, then replayed the exact exploit
against the patched copy to prove it's actually closed — the retest flips the
finding from `still_vulnerable` to `fixed`.

You just launched Vespper DOCX MCP, and your whole surface is Word files being
edited by agents — the same tool class, the same attacker-influenceable path
problem. I'm not selling anything: pre-revenue, one person, and this is the
concrete example I'd want to show you.

Worth 20 minutes to see the reproduction and whether it reaches your server?
Happy to send the write-up + PoC first so you can judge for yourself.

— Parth Bhatt, Epimetheus Red

*Follow-up (day 4):* "Quick bump — the reproduction is one script against a fresh
clone, and the fix + retest are in the same repo. Want it over so you can see for
yourself whether the same class reaches your DOCX tool?"

---

## Target 2 — AgentMail

**Send to:** `support@agentmail.cc` → ask them to forward to the founding team
(verified footer address); or pattern `haakam@agentmail.to` (verify first —
Haakam Aujla, co-founder, ex-Optiver quant)

**Subject:** an agent inbox is one injected email from a sent-message incident

Haakam,

I build attack-and-verify tooling for AI agents, and I've been thinking about
what your exact surface means for security. An agent that reads, extracts from,
and replies to a user's inbox is one injected email away from a sent-message
incident — the injection rides in as email content, and the agent's next tool
call (send, reply, forward) is the payload.

I just proved that class end-to-end on public code: found a path-traversal in a
popular MCP server, reproduced it, patched it, and machine-verified the exploit
no longer lands. I noticed you ship Agent Armor — screening inbound mail before
the agent reads it is exactly the right instinct, and I'd love to test where the
attack surface still is around it.

Pre-revenue, one person, looking for one design partner. Can I show you the
find → fix → verify loop on a mail-agent flow, free, in exchange for candid
feedback? Twenty minutes.

— Parth Bhatt, Epimetheus Red

*Follow-up (day 4):* "Following up once — even if now's not the time, I'd value
10 minutes on where you think your agent's inbox surface is actually exposed."

---

## Target 3 — Mem0

**Send to:** `founders@mem0.ai` (verified on GitHub README)
**Alt:** `taranjeet@mem0.ai` (pattern — verify first; Taranjeet Singh, CEO, co-founder)

**Subject:** poisoned memory → tool call: the injection path I'd test against Mem0

Taranjeet,

I build security tooling for AI agents, and your stack is the one that keeps me
up at night. Mem0 gives agents persistent memory *and* tool access — which means
a poisoned memory isn't just bad context, it becomes a tool call. The attacker
doesn't need to be in the current prompt; they just need to have been in the
history once.

I proved that exfiltration class end-to-end recently: found a real path-traversal
in a widely-used MCP server, reproduced it against a fresh clone, patched it, and
replayed the exploit to verify the fix holds. Same shape — untrusted input
steering an agent toward a filesystem/tool action.

I'm pre-revenue, one person, and I'm looking for one design partner to run that
loop against a memory-and-tools flow. Free, in exchange for your honest read on
whether it's real. Twenty minutes?

— Parth Bhatt, Epimetheus Red

*Follow-up (day 4):* "Quick bump — happy to send the write-up and PoC so you can
judge the find → fix → verify loop on your own time. Either way, where do you
think memory injection actually lands in production today?"

---

## Target 4 — Keycard

**Send to:** no verified public email found. Use X DM (`@KeycardLabs` or
`@ianlivingstone`) or LinkedIn first. If you must email, pattern `ian@keycard.ai`
(verify first — Ian Livingstone, CEO, ex-Snyk CTO; domain confirmed keycard.ai)

**Subject:** you govern agent actions — I test whether the enforcement holds

Ian,

You built Keycard around execution-time access control: the agent can only do
what the task + policy allow *at the moment of the action*. That's exactly where
my work lives — I attack agentic systems and verify whether the guard actually
holds under a real exploit, not a synthetic one.

Concrete example: I recently found and fix-verified a HIGH path-traversal in a
popular MCP server — an agent steered by a poisoned document writes outside its
workspace. The interesting part for you: the enforcement layer *claimed* to
confine it (a suffix check, an OS-permission check) and the exploit sailed past
both. That's the gap between "a policy exists" and "a policy stops an exploit."

Pre-revenue, one person, and I'm not selling — but I'd value 20 minutes to show
you the find → fix → verify loop and get your read on whether your execution-time
model actually stops this class.

— Parth Bhatt, Epimetheus Red

*Follow-up (day 4):* "Bump — the write-up + PoC are ready to send. I'm genuinely
curious whether your runtime enforcement catches this shape; happy to be wrong in
front of you."

---

## Target 5 — Agentcard

**Send to:** no verified public email found. X/LinkedIn DM first (`Karen Serfaty`
— CEO, co-founder, ex-Atlas/Remote; Felipe Abello — CTO, ex-Rappi #1). Pattern
`karen@agentcard.sh` (verify first).

**Subject:** an agent that can spend is the highest-stakes injection target

Karen,

Agents that can pay are the one surface where prompt injection stops being a
data problem and becomes a money problem. An agent with card access, steered by
untrusted input, doesn't leak a file — it authorizes a purchase. That's the
attack class I build for, and I just proved the underlying shape end-to-end:
found a path-traversal in a widely-used MCP server, reproduced it, patched it,
and machine-verified the exploit no longer lands.

You just launched Agentcard with the Purchase Agent and the approval flow — the
place where a *deciding* agent meets a *paying* agent. I'd love to test whether
an injected instruction can push an approval through, and where the human-in-the-
loop actually holds.

Pre-revenue, one person, one design partner — free, in exchange for honest
feedback. Twenty minutes?

— Parth Bhatt, Epimetheus Red

*Follow-up (day 4):* "Bump — no hard sell, I'd genuinely value your take on where
the approval loop's weakest point is. Happy to send the write-up first."

---

## Sending order + tracking

1. **Vespper** (day 1) — verified address, sharpest fit. The finding is nearly
   identical to their surface; highest reply odds.
2. **AgentMail** (day 1-2) — verified support address (forward-on), and they
   already sell Agent Armor, so they care about this exact class.
3. **Mem0** (day 2) — verified founders@ address, memory+tool surface.
4. **Keycard** (day 2-3) — DM route first; email only with a verified address.
5. **Agentcard** (day 3) — DM route first; email only with a verified address.

Keep a sheet: target, address used, sent date, follow-up date, reply? One
follow-up each, then stop. First reply decides the whole next week.

**Honesty check before every send:** the Word-MCP finding is `target_verified`
in the repo (reproduced + fix-verified). The other three findings (SSRF x2,
path-write) are reproduced but NOT yet fix-verified — the emails above only cite
the Word-MCP finding, which is the verified one. If you choose to cite the SSRF
findings in a later round, fix-verify them first — the rule is: only name a
finding that is target_verified.