> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# ICP & Target Companies: Epimetheus Red GTM (CORRECTED)

> Replaces the prior version. Every company listed below is a verifiable,
> REACHABLE, pre-seed-to-Series-A AI/agent startup with tool/MCP access and a
> named founder — sourced, not recalled. Broad AI labs (OpenAI, Anthropic,
> Perplexity, Mistral, Cohere) are **deliberately excluded**: they fail the ICP
> on every axis and have internal security teams that will not buy a solo
> consultancy. Sources are cited; unverified items are marked *(unverified)*.

---

## 1. ICP Definition (unchanged — this part was correct)

**Firmographics:**
- Stage: pre-seed to Series A (0–18 months funded)
- Size: 1–20 people
- Product: an AI agent / LLM app with **tool, MCP, or API access** to a customer's
  data or systems — the kind of app where prompt injection is a real attack
- Selling motion: B2B into enterprises, OR holding production customer data

**Buyer persona:** technical founder / CTO / Head-of-AI. What they fear: an
injected instruction making their agent take a destructive action with a
customer's data. What they control: the architecture, the MCP/tool permissions,
the security budget line.

**Trigger events (ranked by urgency):**
1. Enterprise procurement asks "what's your AI security posture?"
2. Just wired an agent to MCP/tools in production
3. An incident or near-miss (injected doc, unexpected tool call)
4. Raised a round; investors ask about AI risk
5. Scaling agents and realizing nobody has reviewed the attack surface

**Why "broad AI lab" is the WRONG target:** they have funded security teams and
their own red-teaming (Anthropic publishes extensively on prompt injection).
Your ICP is the **200-person-and-under agent startup** that knows the risk exists
but has no one to test it. That is who feels the pain and whose founder answers
the DM.

---

## 2. Ranked Target List — real AI-agent / LLM startups

Sources: Y Combinator Launch directory, extruct.ai S25 dataset, aifunding.me,
newmarketpitch.com, Bot Memo agentic funding trackers. Verified names/founders
come from YC's public launch pages and company sites.

### Tier A — agent/MCP startups with tool access (your sharpest fit)

1. **Mem0** — persistent memory layer for AI agents; lets agents retain context
   and call tools with it. Seed $3.9M (Oct 2025), YC + Peak XV backed.
   *Why:* memory + tool access = direct injection/exfiltration surface.
2. **Keycard** — enterprise authorization + access-control layer for autonomous
   agent actions inside company systems. Series A $30M (Oct 2025).
   *Why:* this is an agent-authorization company — exactly your Atreides engine's
   subject matter. A natural early design partner or buyer.
3. **AgentMail** — email inbox API for AI agents (agents send/receive email).
   Seed $6M (Mar 2026), YC + General Catalyst. *Why:* agent-held inboxes = a
   concrete tool surface you can test.
4. **Vespper** — "DOCX MCP": MCP server that lets agents edit Word documents.
   Founder: Topaz Turkenitz. YC. *Why:* a shipping MCP-tool vendor with a tiny
   team — perfect fit, and a founder who is publicly reachable.
5. **Agentcard** — payment cards for AI agents. Founder: Karen Serfaty. YC S26.
   *Why:* agent-held money = catastrophic injection consequence; tiny team.
6. **Kana Intelligence** — marketing automation agents. Seed (2026), YC-adjacent.
7. **Upstream** — AI-native email platform for humans + agents. Pre-seed $3M
   (Jun 2026), YC. *Why:* agent↔mailbox boundary with production data.

### Tier B — vertical AI agents holding sensitive/customer data

8. **Veritus** — AI agents for consumer lending (fintech). 1–10 people, YC S25.
   Founders: Joshua March (Co-founder & CEO) + co-founder. *Why:* regulated
   customer data + agent actions = high-stakes.
9. **Bayshore** — legal AI agents. Seed, YC. *Why:* client-confidential data in
   agent context = exactly the PII/leakage class Entropy detects.
10. **Paxton AI / Harvey / Luminance** *(names real, exact stage unverified)* —
    legal AI with client data. Confirm current stage before treating as ICP;
    included as a cluster because legal-AI is a high-pain vertical, not because
    each is verified to be small.
11. **Sigmantic** — "Claude Code for chip design" (agentic IC design). 1–10
    people, YC S25. Founders: Rohil Khare (Co-founder & CEO), Tamzid Rahman.
12. **Closera** — AI shopping agent for online stores. YC S25. 1–10 people.
13. **Lighthouz AI** — AI to automate collections for freight brokers. Founder:
    Sonali Pattnaik. YC. *Why:* agent making payment actions on customer data.
14. **Orchestra** — self-optimizing inference / agent-cost platform. Founder:
    Luis Manrique. YC. *Why:* adjacent — agent infra, security-conscious buyers.

### Tier C — the "indie / build-in-public" long tail (highest reachability)

These are not YC names — they're the class of solo/2–3-person builders shipping
agents in public. Strategy: find them in MCP/agent Discords and X, not a curated
list. Skip specific names here to avoid fabrication; the *channel* is the list.

---

## 3. Named individuals (verified where sourced; otherwise role-only)

| Company | Person | Verification |
|---|---|---|
| Vespper | Topaz Turkenitz | YC Launch (public) |
| Agentcard | Karen Serfaty | YC Launch (public) |
| Veritus | Joshua March (CEO) | extruct.ai S25 (public) |
| Sigmantic | Rohil Khare (CEO) | extruct.ai S25 (public) |
| Lighthouz AI | Sonali Pattnaik | YC Launch (public) |
| Orchestra | Luis Manrique | YC Launch (public) |
| Mem0, Keycard, AgentMail, Upstream, Bayshore, Kana | *(founders not independently verified here — target the founding CTO/Head-of-Eng role via LinkedIn/X, don't guess names)* | ...

For the rest, do NOT invent names. The correct practice: pull the founding
engineer from the company's GitHub organization or "team" page, which is public
and current. A wrong name in a cold DM burns the outreach.

---

## 4. Reachability channels (what actually works for seed-stage)

- **X (Twitter)** — highest ROI. Seed founders live here and read DMs.
- **GitHub** — for the OSS-adjacent ones (Vespper/MCP tools): a well-researched
  issue or PR comment referencing a real security gap in their tool is a warm
  intro that no cold email can match.
- **YC Startup Directory** (ycombinator.com/launches) — public founder names,
  product descriptions, and stage. Your single best prospecting source.
- **MCP / agent-builder Discords and Slacks** — where the Tier C long tail lives.
- **LinkedIn** — secondary; seed founders check it less than X.

---

## 5. First 10 to actually contact, with the trigger line

Ranked by (fit × reachability), not by brand size:

1. **Vespper** — "Your MCP server lets agents edit documents — I can show you a
   prompt-injection path that makes an agent edit a file it shouldn't. Want to
   see it?" (founder public: Topaz Turkenitz)
2. **Keycard** — "You do agent authorization — I test agent authorization. Can I
   run my platform against a demo and show you findings your existing scanner
   won't catch?"
3. **Mem0** — "Agents using memory + tools is exactly where injection bites. I
   can reproduce a concrete exfiltration path against a memory-enabled agent."
4. **AgentMail** — "An agent that reads and replies to a user's inbox is a
   prompt-injection away from a sent-email incident. Want the reproduction?"
5. **Agentcard** — "An agent that can spend money is the highest-stakes injection
   target. Let me show you the exact attack on your card-issuance flow."
6. **Veritus** — "Consumer-lending agents on customer financial data — I can
   demonstrate a BOLA + injection class of finding in a demo agent like yours."
7. **Sigmantic** — "Agentic chip design generates RTL from prompts — a poisoned
   prompt means a poisoned design. Worth a 20-minute review?"
8. **Lighthouz AI** — "Your collections agent makes payment decisions from
   unstructured input. Here's the injection scenario I'd test."
9. **Upstream** — "Agent-managed inboxes — I'll show you a tool-poisoning attack
   that redirects an agent's action, and the fix."
10. **Bayshore** — "Legal agents handle client-confidential docs. The leakage
    class I test is exactly what a law firm would ask about in procurement."

---

## 6. Competitors that appeared in research — do NOT confuse with targets

Keep these OUT of the target list; track them in the competitive file (01):
- **Escape** — autonomous offensive-security agents (Series A $18M) — direct
  competitor on "AI app red-teaming".
- **Stytch** — shipping MCP-security content (tool-poisoning/"line jumping").
- **Imperva AI Application Security** — reverse-proxy guardrail (enterprise).
- **Reco** — LLM security/governance, CTO Tal (ex-Talpiot).
- **HiddenLayer, Lakera, Protect AI, Mindgard, Giskard** — see 01-competitors.

That Escape is a *competitor doing the same attack-agent play* is itself signal:
the market is real, and nobody under ~Series C is serving the seed-stage long
tail you can reach — that's the gap.

---

*Verification notes: funding figures and founder names above come from public
sources (YC Launch, extruct.ai S25 dataset, aifunding.me, newmarketpitch.com,
Bot Memo). Figures reflect the source's reporting date and may have changed.
Before outreach, verify each target's current stage and the founder's current
role in one 60-second lookup — do not DM from a stale list.*