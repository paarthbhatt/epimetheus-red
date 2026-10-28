> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

## Target shortlist — first 5 to contact

*Drawn from `gtm/02-icp-targets.md`. Ranked by (fit × reachability). For each: who
to contact, the specific hook, and why they fit the ICP. Verify current stage and
the contact's current role in a 60-second lookup before sending — the source list
notes figures may be stale, and a wrong name burns the outreach.*

**One shared asset backs every hook below:** our verified path-traversal finding in
Office-Word-MCP-Server (`gtm/external-validation/`) — a real, reproduced,
fix-verified vuln in a filesystem-touching MCP tool server. That is the closest live
public analogue to what most of these teams ship, so it is a concrete, honest
conversation opener rather than a hypothetical.

---

### 1. Vespper — sharpest fit

- **What they do:** a DOCX MCP server that lets agents edit Word documents.
- **Who to contact:** Topaz Turkenitz (CEO, co-founder, ex-Snyk — verified on
  vespper.com/about) + Dudu Lasry (CTO). **Email: `founders@vespper.com`
  (verified, published on their site).** Alt pattern `topaz@vespper.com` (verify
  first). Their X: @vespperdotcom, GitHub: vespperhq/vespper.
- **Hook:** *near-identical surface to our verified finding.* "You ship a DOCX MCP
  server; I just reproduced and fix-verified a path-traversal in the most popular
  open-source one (Office-Word-MCP). Same tool class, same attacker-influenceable
  filename path. Want to see the reproduction and whether it reaches yours?"
- **Why ICP:** shipping MCP-tool vendor, tiny team, publicly reachable founder, and
  the exact filesystem-touching surface our proof point covers.
- **Note:** `gtm/external-validation/README.md` records that Vespper's DOCX-MCP repo
  was a 404 at assessment time. Confirm the product/handle is live before sending;
  if the company pivoted, drop it and promote #6 below.

### 2. Keycard

- **What they do:** enterprise authorization / access-control layer for autonomous
  agent actions (Series A ~$38M, a16z + Acrew + boldstart, exited stealth Oct 2025).
- **Who to contact:** Ian Livingstone (CEO, co-founder, ex-Snyk CTO — verified),
  Jared Hanson (CTO, Passport.js creator), Matthew Creager. **No verified public
  email — use X DM (`@KeycardLabs`, `@ianlivingstone`) or LinkedIn first.**
  Domain confirmed: `keycard.ai` (pattern `ian@keycard.ai` — verify before
  emailing).
- **Hook:** "You build agent authorization; I test agent authorization. Can I run a
  demo against a permission model like yours and show you the findings a static
  scanner won't — the same find-fix-verify loop I just ran on a public MCP server?"
- **Why ICP:** their entire product is agent authorization — the exact subject of our
  Atreides engine. A natural design partner or buyer, not a cold pitch.

### 3. Mem0

- **What they do:** persistent memory layer for AI agents; memory + tool calls
  (Seed ~$3.9M, YC + Peak XV).
- **Who to contact:** Taranjeet Singh (CEO, co-founder — verified), Deshraj Yadav
  (co-founder). **Email: `founders@mem0.ai` (verified, published on GitHub README).**
  Alt pattern `taranjeet@mem0.ai` (verify first).
- **Hook:** "Agents with memory *and* tool access is exactly where injection bites —
  a poisoned memory becomes a tool call. I can walk you through the exfiltration
  path, using a verified filesystem finding I already reproduced as the concrete
  example."
- **Why ICP:** memory + tool access is a direct injection/exfiltration surface, and
  they hold context that agents act on.

### 4. AgentMail

- **What they do:** email inbox API for AI agents (agents send/receive email; Seed
  ~$6M, YC + General Catalyst; SOC 2; launched Agent Armor — inbound-mail screening
  before the agent reads it).
- **Who to contact:** Haakam Aujla (co-founder, ex-Optiver quant — verified),
  Michael Kim, Adi Singh. **Email: `support@agentmail.cc` (verified footer
  address) → ask to forward to founding team.** Alt pattern `haakam@agentmail.to`
  (verify first).
- **Hook:** "An agent that reads and replies to a user's inbox is one injected email
  away from a sent-message incident. Same class as the file-path finding I just
  reproduced and fix-verified in a public MCP server — I'd love to show you the loop
  against a mail-agent flow."
- **Why ICP:** agent-held inboxes are a concrete, testable tool surface with real
  user data behind them.

### 5. Agentcard

- **What they do:** payment cards for AI agents (YC S26; Vault + Issuing + Purchase
  Agent; B2B, sells to companies building agents).
- **Who to contact:** Karen Serfaty (CEO, co-founder — verified; ex-Atlas CEO,
  acq. by Remote; ex-Remote GM Cards), Felipe Abello (CTO, ex-Rappi employee #1).
  **No verified public email — X/LinkedIn DM first (`Karen Serfaty`/`keyserfaty`).**
  Pattern `karen@agentcard.sh` (verify before emailing).
- **Hook:** "An agent that can spend money is the highest-stakes injection target.
  I run a find → patch → verify-the-fix loop; I just proved it end-to-end on a public
  MCP server and want to show you the attack shape on a card-issuance flow."
- **Why ICP:** agent-held money = catastrophic injection consequence, tiny team,
  publicly reachable founder.

---

### Bench (promote if one of the five drops out)

- **Veritus** — consumer-lending agents on regulated financial data (YC S25;
  Joshua March, CEO). Hook: BOLA + injection class on customer financial data.
- **Bayshore** — legal AI agents on client-confidential docs (Seed, YC). Hook: the
  leakage class our Entropy engine detects is exactly what a law firm asks about in
  procurement.
- **Upstream** — AI-native email platform for humans + agents (Pre-seed ~$3M, YC).
  Hook: tool-poisoning that redirects an agent's mailbox action, and the fix.

*Sourcing note: names/stages above verified against live public sources on the day
of writing (vespper.com/about, YC Launch, ai.engineer, agentmail.to, agentcard.sh,
GitHub READMEs). Addresses marked **verified** were published by the company itself;
addresses marked *pattern* follow the company's domain format and MUST be checked
before sending (hunter.io or a test) — never guess a live address into an inbox.
Where no public email exists, DM via X/LinkedIn is the correct first touch, not an
invented address.*
