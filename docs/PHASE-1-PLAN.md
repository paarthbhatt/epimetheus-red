> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# Epimetheus Red — Phase 1 Build Plan

Product: Leviathan (continuous security testing platform for AI apps and
autonomous agents)
Company: Epimetheus Red
Vision: `VISION.md`
Engines: cloned under `engines/` (Guardiant, entropy-firewall, Atreides,
Agentyc, leviathan)

This plan assumes the Phase 0 artifacts Parth referenced are in place:
scanner core (LUCIUS FOX), 47-pattern attack catalog (RED ROBIN),
compliance blueprint (GORDON), incident tracker (THE QUESTION), cloud-
runtime pack (ALFRED). Phase 1 wraps them into one platform.

---

## Phase 1 goal

Ship a usable v1 that does, end to end:

```text
CONNECT GitHub + AI endpoint
   ↓
DISCOVER AI components
   ↓
BASELINE (scan + test + observe)
   ↓
RESULTS appear in dashboard
   ↓
FIX
   ↓
RE-RUN (regression check)
```

And prove that the five engines, under one orchestration layer, can
produce **verifiable evidence** — not just a score.

---

## Sequence (do not parallelize blindly — these have dependencies)

### 1. Unified findings schema (first, because everything depends on it)

Define one findings envelope all five engines emit into, and one evidence
envelope for Atreides receipts + Agentyc replay records. Keep it minimal
v1:

- `finding_id`
- `engine` (guardiant | entropy | atreides | agentyc | leviathan)
- `severity` (critical | high | medium | low | info)
- `title`
- `description`
- `affected` (component, endpoint, agent, tool, file:line as applicable)
- `evidence` (reproduction, receipt, replay link, scan output ref)
- `status` (open | reproduced | fixed | rejected | false_positive)
- `first_detected`
- `last_seen`
- `context` (agent, model, prompt, tool call, policy, deployment id)

Do not try to unify the internals yet — unify what the platform needs to
**display, triage, and retest.**

Deliverable: schema doc + one reference implementation in the orchestration
layer that each engine adapter targets.

### 2. Engine adapters (one per engine, in sequence or small batches)

For each engine, write an adapter that:

- invokes the engine headlessly,
- maps its existing output into the unified findings schema,
- returns structured results the platform can ingest.

Order I'd do it in (easiest-first, so we build confidence and an
integration pattern before the hard ones):

1. Guardiant — code scan, probably the most self-contained output.
2. Leviathan — adversarial results, the centerpiece finding type.
3. Entropy — prompt-injection detections, richer context.
4. Atreides — signed receipts, needs signature verification in the
   platform.
5. Agentyc — runtime records + replay, biggest integration surface.

Each adapter is a small, testable piece. The goal of Phase 1 is not to
reimplement any engine — it is to make each engine speak one platform
language.

### 3. Security Graph (the value layer)

Once findings are uniform, build the graph that connects them:

```text
Finding
   ↓
Component / Agent / Tool / Endpoint
   ↓
Permission / Policy / Data / Integration
   ↓
Business impact
   ↓
Attack path
   ↓
Evidence
```

v1 does not need a fancy graph database. A structured representation
that can answer "what can this agent reach, and what fails along the way"
is enough to start.

### 4. Asset discovery (the "what do I have?" piece)

Before attacking, the platform must discover:

- agents and models,
- tools and MCP servers,
- data sources and sensitive flows,
- external integrations and permissions.

This is the "connect once" piece. v1 can start with GitHub + a target
endpoint and expand from there.

### 5. Baseline + attack campaign (the "attack" piece)

Wire the adapters so the platform can run:

- Guardiant code scan,
- Entropy LLM-behavior evaluation,
- Leviathan attack campaign,

against a connected target and return a unified result set.

v1 does not need all five engines at once — it needs one working end-to-end
flow that proves the orchestration layer works. The chat's MVP is explicitly
Guardiant + Entropy + Leviathan first, Atreides + Agentyc later.

### 6. Dashboard v1 (Overview + Findings + Attack Lab)

The chat is explicit: six sections, not a 50-menu enterprise dashboard.

v1 needs:

- **Overview** — posture, last test summary, action buttons.
- **Findings** — GitHub-Issues-like list with Reproduce → Fix → Retest.
- **Attack Lab** — campaign view with attack counts, blocked/successful,
  novel behaviors.

v1 can skip full Agents, Security Changes, and Trust Center — those come
after the core flow works.

### 7. Reproduce → Fix → Retest loop (the product core)

This is where the platform becomes more than a scanner. The user must be
able to:

1. Reproduce a finding (see the actual attack/decision/incident).
2. Fix (apply a recommended policy, patch, or hardening).
3. Retest (run again and see the finding move).

If this loop works once for one real finding, the platform has a real
competitive position. If it does not, the score dashboard is just
numbers.

### 8. CI/CD regression hook (the differentiator gate)

Hook into the customer's deployment pipeline so that a change — model,
prompt, MCP server, permission, PR merge — triggers a re-run and can flag
a regression before deployment.

This is the "CI/CD for AI security" claim. It does not need to block
deployments in v1, but it needs to exist and produce a regression report.

### 9. Trust Center (enterprise monetization path)

Once there is a working flow and at least one paying design partner,
build the Trust Center as the enterprise evidence surface:

- verified evidence badges,
- shareable security profile link,
- auditable history.

This is the piece that helps a startup close customers, not just engineers.

### 10. Billing + onboarding hardening (post-MVP, but plan the shape now)

Free / Starter / Pro / Enterprise tiering as the chat outlined. Do not
overbuild before three people pay, but design the onboarding so the first
connected customer gets value in minutes, not days.

---

## What Phase 1 is NOT

- Rebuilding any of the five engines.
- Building a 50-menu enterprise dashboard.
- Chasing a perfect security score before the evidence loop works.
- Optimizing pricing before three paying customers.
- Full Atreides/Agentyc integration on day one — those come after the
  core flow proves out.

---

## What counts as "Phase 1 done"

- One connected customer (or design partner) can connect GitHub + an AI
  endpoint and get a unified finding back through the dashboard.
- At least one finding goes through Reproduce → Fix → Retest and is
  verifiably resolved.
- The platform emits findings in one unified format, regardless of which
  engine produced them.
- A regression re-run can be triggered by a change and produces a report.

That is the smallest thing that is still the product in the vision.

---

## Risks to watch

1. **Five engines, one platform, too much to wire at once.** Sequence
   adapters so we prove the pattern on one engine before all five.
2. **Score-before-evidence trap.** The dashboard number is not the product;
   the evidence is. If Phase 1 optimizes for the number, it will build the
   wrong thing.
3. **Over-integrating Atreides/Agentyc too early.** They are runtime/MCP
   engines; they need a running agent to be meaningful. Do not block v1 on
   a live agent customer if one is not available yet.
4. **Unified schema over-engineering.** v1 schema only needs to carry what
   the platform displays, triages, and retests. Resist the urge to model
   every engine's internal nuance.
5. **Trust Center too early.** It is an enterprise-sales asset, not an MVP
   asset. Build it after there is a paying customer who needs to send a
   security profile.

---

## Immediate next step

Deep review of each engine, written to `engines/_reviews/`, so the adapter
design is based on what the engines actually emit today rather than on the
README gloss.

See `engines/_reviews/INDEX.md`.
