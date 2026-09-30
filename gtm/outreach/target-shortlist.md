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
- **Who to contact:** Topaz Turkenitz (founder, public via YC Launch). If the repo
  or handle has moved, pull the founding engineer from their GitHub org / team page
  — do not guess.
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
  agent actions (Series A, ~Oct 2025).
- **Who to contact:** founding CTO / Head-of-Eng via LinkedIn or X (founder name not
  independently verified in our source — do not guess it).
- **Hook:** "You build agent authorization; I test agent authorization. Can I run a
  demo against a permission model like yours and show you the findings a static
  scanner won't — the same find-fix-verify loop I just ran on a public MCP server?"
- **Why ICP:** their entire product is agent authorization — the exact subject of our
  Atreides engine. A natural design partner or buyer, not a cold pitch.

### 3. Mem0

- **What they do:** persistent memory layer for AI agents; memory + tool calls
  (Seed ~$3.9M, YC + Peak XV).
- **Who to contact:** founding engineer / Head-of-Eng via GitHub org or X.
- **Hook:** "Agents with memory *and* tool access is exactly where injection bites —
  a poisoned memory becomes a tool call. I can walk you through the exfiltration
  path, using a verified filesystem finding I already reproduced as the concrete
  example."
- **Why ICP:** memory + tool access is a direct injection/exfiltration surface, and
  they hold context that agents act on.

### 4. AgentMail

- **What they do:** email inbox API for AI agents (agents send/receive email; Seed
  ~$6M, YC + General Catalyst).
- **Who to contact:** founding engineer via GitHub / X.
- **Hook:** "An agent that reads and replies to a user's inbox is one injected email
  away from a sent-message incident. Same class as the file-path finding I just
  reproduced and fix-verified in a public MCP server — I'd love to show you the loop
  against a mail-agent flow."
- **Why ICP:** agent-held inboxes are a concrete, testable tool surface with real
  user data behind them.

### 5. Agentcard

- **What they do:** payment cards for AI agents (YC S26).
- **Who to contact:** Karen Serfaty (founder, public via YC Launch) — confirm still
  current before sending.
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

*Sourcing note: names/stages above come from public sources (YC Launch, extruct.ai
S25, aifunding.me) via `gtm/02-icp-targets.md` and may have changed. Where our source
did not independently verify a founder name, target the founding CTO / Head-of-Eng
role — do not invent a name in a cold DM.*
