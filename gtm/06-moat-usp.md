> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# 06 — Moat, USP & Product Defensibility (MIKA)

**Author**: Mika (chief-of-staff agent)
**Date**: 2026-09-22
**Basis**: `oracle.md` brief (competitive landscape, sibling task), `VISION.md`, platform `README.md`, `attack-catalog.md`, `INDEX.md`
**Tone**: honest and critical — this document attacks the founder's own moat thesis where reality warrants it.

> Short version: the USP is real but *positioned*, not yet a *moat*. Today Epimetheus Red has a unified findings **schema with a fix→retest status loop** wired to three of five engines. The connected, evidence-backed **security graph** — the thing that would be genuinely hard to copy — is mostly **not built yet**. The moat is earned only by shipping the graph as a real data model and then compounding it with data. This document sizes exactly how far along that path the company is.

---

## 1. The USP in one sentence — and the honest defense

> **Epimetheus Red is a security service that verifies AI fixes, productizing into continuous testing.**

### Why this is genuinely hard to copy

1. **It spans multiple specialized domains, and most competitors own one or two.** The 2026 market split cleanly into two camps (verified by current landscape scans):

   - *Offense-only / scanner-heritage*: Promptfoo (now OpenAI), Garak (NVIDIA), Giskard, PyRIT (Microsoft), Lakera Red. These test prompts, RAG, and agents, and stop at the report.
   - *Runtime/guardrail-heritage*: Lakera Guard, HiddenLayer runtime, Mindgard guardrails. These defend production traffic, and bolt testing on as a secondary muscle.
   - Epimetheus Red's thesis is that neither camp can close the loop end-to-end, because it requires *building research engines in every layer*: static code, prompt injection, adversarial, MCP/authorization, runtime. The founder already has engines across these domains (three wired in the default path: Guardiant, Entropy, Leviathan; two standalone in Phase 2: Atreides, Agentyc); a funded competitor starting today would need years of R&D across multiple specialties to match depth across layers — or a pile of acquisitions and a hard integration problem.

2. **The graph is a data model, not a feature.** A connected graph (vuln → agent → tool → permission → data → business impact → attack path → evidence) is something competitors can *claim* in one slide and deliver only after years of telemetry, correlation logic, and historical data. Several vendors now claim "agentic security posture" — but no verified competitor ships a first-class cross-layer graph as the product's core data structure. The closest claims (Mindgard's continuous assessment, NeuralTrust's offense→runtime loop) still stop at *reporting* or *enforcement* rather than a connected, queryable impact path.

3. **Fix→verification is a loop, not a report.** Re-running the *same* exploit after a fix and proving it now fails requires an execution harness plus deterministic replay fidelity. Vendors that are offense-only can retest a prompt; they can't verify that an *authorization policy* blocked an attack path. Vendors that are runtime-only never ran the attack in the first place. The closed loop needs both sides under one roof.

### What must be true for this to be a *moat* and not a *positioning claim*

- **The edges must be real, not inferred labels.** If the "graph" is two JOINed tables with a `relationship` column filled by heuristics, it is not a moat — it is a dashboard feature any competitor can clone in a sprint. Each edge must carry evidence (a replay, a trace, a policy hit) that an auditor can check. This is the exact standard BATWOMAN already set in `attack-catalog.md` (hash-chained, reproducible findings) — the graph must inherit it or it stays a marketing slide.
- **Correlation must be automatic and cross-engine.** "A prompt-injection finding in engine B coincides with an authz finding in engine C about the same tool" must be detected by the platform, not assembled by a human analyst after export. If a human builds the chain, the moat is the analyst, and the analyst is scalable to exactly one.
- **Reproduction must be deterministic.** The brief's own promise is "deterministic 100% replayability on Critical/High" — until a fix is provable on re-run, "Fix→Retest" is a status badge.
- **A reference customer must visibly traverse the whole chain.** One real finding that starts in code, propagates through an agent→tool→permission→data edge chain, is reproduced, fixed, and shown to fail re-test is the *existence proof* of the moat. Until that exists, the moat is a claim measured in words, not evidence.

---

## 2. Competitor feature-matrix across the 5 engine categories

Facts verified against public sources and mid-2026 landscape reviews; claims I could not independently verify are marked *(unverified)*. Weaknesses are stated from those same sources, not from vendor marketing.

| Vendor / tool | Code (Guardiant) | Prompt/LLM (Entropy) | Adversarial (Leviathan) | Agent authz / MCP (Atreides) | Runtime (Agentyc) | Connected graph | Fix→Retest loop |
|---|---|---|---|---|---|---|---|
| **Epimetheus Red** | ✅ (MVP live) | ✅ (MVP live) | ✅ (MVP live) | 🟡 Phase 2 (planned) | 🟡 Phase 2 (planned) | 🟡 Schema + evidence store only; entity edges not built | 🟡 Status lifecycle only; not yet reproducible |
| **Mindgard** | ❌ | ✅ | ✅ | 🟡 agent misuse coverage | ✅ runtime guardrails | ❌ report-oriented | 🟡 continuous re-assessment, no closed fix-proof |
| **Giskard (OSS + Hub)** | ❌ | ✅ | ✅ | 🟡 agent testing *(unverified depth)* | ❌ no first-party runtime | ❌ | ❌ |
| **Lakera Red + Guard (Check Point)** | ❌ | ✅ (injection-centric) | ✅ | 🟡 agent/MCP *(unverified)* | ✅ (Guard) | ❌ | 🟡 test→guard round-trip, not a proof loop |
| **HiddenLayer (AISec / AutoRT)** | ❌ (model supply chain, not code) | ✅ | ✅ | 🟡 *(unverified)* | ✅ runtime | ❌ | ❌ |
| **Robust Intelligence (Cisco)** | 🟡 code-adjacent *(unverified)* | ✅ | ✅ | 🟡 *(unverified)* | 🟡 *(unverified)* | ❌ | ❌ |
| **Protect AI → Prisma Cloud (Palo Alto)** | ✅ inherited AppSec stack | ✅ | ✅ | 🟡 agent *(unverified)* | ❌ *(unverified)* | 🟡 has ASPM graph, not AI-entity graph | ❌ |
| **Promptfoo (↳ OpenAI)** | 🟡 LLM-aware code scan | ✅ | ✅ | ✅ MCP plugins (rbac/bola/bfla/tool-discovery) | 🟡 tracing/telemetry, not runtime defense | ❌ flat findings | 🟡 DIY regression evals in CI |
| **Garak (NVIDIA)** | ❌ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **PyRIT (Microsoft)** | ❌ | ✅ (lib/framework) | ✅ (lib/framework) | ❌ | ❌ | ❌ | ❌ |
| **NeuralTrust** | ❌ | ✅ | ✅ | 🟡 agent *(unverified)* | ✅ closed loop | ❌ | 🟡 off→runtime loop, no cross-genre graph |
| **Lasso Security** | ❌ | 🟡 | 🟡 | ✅ MCP/tool focus | 🟡 *(unverified)* | ❌ | ❌ |
| **SPLX (Zscaler)** | ❌ | ✅ | ✅ | 🟡 *(unverified)* | ✅ *(unverified)* | ❌ | ❌ |
| **Legacy ASPM/pentest (Horizon3, Cobalt, Synack, Pentera)** | ✅ classic SAST/DAST | ❌ | ❌ thin AI | ❌ | ❌ | 🟡 infra graph only | 🟡 manual re-test only |

**Reading the matrix honestly:**

- **Nobody competes across all five cells.** The market is either scanner-heritage (left half of the matrix) or runtime-heritage (right half). Epimetheus Red's front-end positioning is that *no one owns the whole first row*. That claim survives — *today*.
- **Two cells are the true differentiators: connected graph and a closed, reproducible Fix→Retest.** Of the verified competitors, only **NeuralTrust** claims a closed offense→runtime loop, and it does not span code or authz policy; **Promptfoo** has agent tracing + CI regression evals (partially closing the retest loop) but no graph and, post-acquisition, an independence problem. **Palo Alto's ASPM graph** is the closest thing to a "graph" story, but it is an *infrastructure* graph, not an AI-entity graph — Prisma Cloud inherited Protect AI's model scanning, not a cross-layer AI security graph.
- **The whitespace is real but narrow.** It is: *a high-touch assessment service that runs multi-engine campaigns (Guardiant, Entropy, Leviathan default; Atreides, Agentyc Phase 2), uncovers real exploit chains, and productizes the verified-fix retest loop into continuous testing*. The window stays open only while the acquisitions (OpenAI/Promptfoo, Check Point/Lakera, Zscaler/SPLX, PaloAlto/ProtectAI) are still digesting — each is a distribution-asset now pointed at a different center of gravity.

---

## 3. The moat: current reality vs future potential

### What exists today (September 2026 — from `platform/README.md`, `VISION.md`)

- ✅ **Unified `Finding`/`Evidence`/`SecurityNode` schema** — one contract across engines; "which engine found it" is a field.
- ✅ **Three engines wired in one campaign**: Guardiant (code), Entropy (prompt/LLM), Leviathan (adversarial). Concurrent fan-out, per-engine graceful skip.
- ✅ **Persistent graph store** (sqlite) for findings + evidence, REST API, dashboard.
- ✅ **A lifecycle status endpoint** (`reproduce → fix → retest`).
- ✅ An **auditor-grade attack catalog** (6 classes, 47+ patterns, MITRE ATLAS / OWASP LLM cross-mapped) and a stated deterministic-replay standard — as *documentation*, not yet as shipped platform functionality.

### What is missing (the honest gap)

- ❌ **The entity graph itself.** Today's "graph" is a findings store with evidence blobs and status transitions. There are **no agent, tool, permission, data, or business-impact nodes, and no edges** — that is the actual "security graph" the founder's moat rests on. The `agent → tool → permission → data → business impact → attack path` chain described in VISION is design fiction today.
- ❌ **Atreides (authz/MCP) and Agentyc (runtime)** are Phase 2 and unbuilt in the platform; they are the two engines whose *cross-linking with adversarial findings* is the whole point of the graph.
- ❌ **Cross-engine correlation** (finding in Leviathan about the same tool flagged by Atreides) — not implemented.
- ❌ **Reproducible re-test**: the status loop exists; the verifier (re-run the identical attack, prove it fails, hash the result into the evidence chain) is not shipped.
- ❌ **Benchmark / anonymized posture corpus** — referenced in GTM copy ("2026 Agentic Vulnerability Benchmark") but not an accreted dataset yet.

### The 3–5 year moat, if executed

If Phase 2 ships, the graph becomes organic, and every real engagement accretes:

1. **The graph as the product.** Each customer's connected AI attack-surface map becomes a compound asset: it makes the *next* campaign cheaper (re-test only changed edges), which makes price/performance improve with tenure — a switching cost no per-scan competitor has.
2. **The data flywheel → an authoritative benchmark.** Real incidents + reproducible attacks + anonymized posture → a benchmark that auditors, insurers, and CISOs treat as the neutral reference (think OWASP LLM Top 10, but *measured, not curated*). Whoever owns the benchmark owns the category narrative and the procurement conversation.
3. **Fix-verification as an assurance artifact.** Insurers and SOC 2/ISO 42001 auditors start demanding *evidence* that AI controls work; a platform that can produce a hash-chained reproduce→fix→verify trail becomes the compliance currency. That is a defensible, revenue-bearing position no scanner-tool competes for.

The 3–5 year moat is **graph + data + assurance standard** — but they compound in that order and only if the graph ships first. Without the graph, the data and the benchmark are just a blog post.

---

## 4. Data / network moats that emerge over time

These exist only if the flywheel is fed by real, consented, deduplicated work — they do not exist by default:

| Asset | Status | What would make it a moat |
|---|---|---|
| **Agent-incident registry** (`agent-incident-tracker` repo exists) | Established repo, content depth unverified | The registry becomes the community source of truth for "how AI agents actually break in production." Real incidents → new attack classes → catalog growth → engine coverage (VISION's "novel behaviors"). Only a moat if it is *him* feeding the catalog, not a static list. |
| **Reproducible-attack catalog** | Rich today (6 classes, 47+ patterns, replay standard designed) | If each catalog entry ships as a one-command replay container, the catalog is beatable as a listing — its moat is the *replay harness* (deterministic re-execution) wrapped around it. Open-source repos publish the same techniques within weeks; defensibility is in the harness + cross-engine evidence binding, not the list. |
| **Benchmark / posture corpus** | Referenced in GTM, zero data accreted | Anonymized cross-deployment posture data → benchmark → neutral reference in auditor/insurer conversations. This is the *strongest* long-term data moat and the most delayed one (needs N paying customers first). |
| **Fix-verification evidence corpus** | Not accumulated | Every `fix → retest → verified` record is evidence that can be turned into "resistance baselines per stack" — defensible, hard to de-anonymize, valuable. (Design the schema to make it queryable from day one.) |

**The trap to avoid:** a public catalog that dumps techniques faster than the harness keeps them reproducible, and unconsented or raw incident data that creates liability. The moat is not *having* the data; it is *keeping the loop closed on it*.

---

## 5. What would make the moat collapse (honest)

1. **LLM providers shipping native security.** The biggest structural threat, and it is *already materializing*: **OpenAI acquired Promptfoo (March 2026, ~$86M)** — the OSS tool that already has MCP plugins and CI fix-regression evals. Anthropic and Microsoft are in the same lane (PyRIT, Defender). Providers own the model layer, the telemetry, and the integration surface; a "prompt + agent security" product native to the platform out-prices and out-distributes any third party. The defense is depth the providers won't build: code-layer, cross-vendor graphs, and audit-grade fix verification.
2. **A funded generalist bundling it.** Palo Alto already absorbed Protect AI into Prisma Cloud; Check Point absorbed Lakera; Zscaler absorbed SPLX. The moment one ships a credible *AI-entity graph* on top of an existing ASPM distribution, Epimetheus Red's five-engine span stops being a differentiator and becomes a feature comparison against a much bigger booth. This is the fastest realistic collapse vector.
3. **Open source eating it.** Promptfoo + Garak + PyRIT already do prompt/adversarial work for free. If an open-source agent-security graph (the ASPM-on-AI trend) emerges with CI-native fix-verification, the closed proprietary loop loses its scarcity. The proprietary edge must be *cross-engine correlation quality + evidence integrity + support/assurance*, not the presence of a graph.
4. **MCP authorization standardizing.** If the Model Context Protocol ecosystem converges on standardized, universal permissions/authz profiles, Atreides' wedge ("we lock down your MCP tools") shrinks to implementation detail for the agent frameworks themselves. The moat then depends on the *graph + adversarial* story, not authz.
5. **The "graph" staying a positioning claim.** If the shipped product is still "a flat findings list with a status column" 12 months from now, competitors will claim graphs too, the founder's slide stops differentiating, and the data moat never accrues. **This is the self-inflicted collapse — and the one fully under the founder's control.**
6. **Solo-founder execution risk.** The number-one moat killer in a services-first shop is attrition: one person building five engines, the platform, and the sales. The graph ships only if the roadmap is ruthless about Phase 2; a services backlog that consumes the founder full-time for six months is a real moat-deferral risk.

---

## 6. Website USP draft + a "why us" that survives scrutiny

### Headline (honest draft)

> **Security service that verifies AI fixes, productizing into continuous testing.**

### Body (honest draft)

> Epimetheus Red tests your AI applications and autonomous agents across code, prompts, and adversarial attack paths—and deterministically proves your fixes actually hold.
>
> No flat vulnerability lists. No "resolved" checkboxes in Jira. Verified exploit chains, from code flaw to tool impact, with reproducible proof receipts an auditor can check.

### Three-bullet "why us" (scrutiny-proof because it describes what must exist)

- **Wired multi-engine baseline.** Static code analysis (Guardiant), prompt injection defense (Entropy), and adversarial red-teaming (Leviathan) wired in a unified runner, with MCP and runtime adapters in Phase 2.
- **Evidence, not alerts.** Every finding carries a reproducible attack path you can re-run, and every fix is verified by re-running the exact exploit to failure.
- **Continuous testing retainer.** Once a fix is verified, the retest harness decouples into a continuous regression suite that alerts whenever new prompts, code, or model updates break posture.

**Why these three survive scrutiny:** each is a *capability claim* that can be demonstrated in an assessment readout (`what should be true: a reproducible exploit on a staging scope`, `a fix re-run failing`, `a posture delta`). If any cannot be demonstrated on a real target, it should come off the site.

---

## Bottom line

The moat thesis has one genuine claim: **no verified competitor closes the fix-verification loop by re-running identical exploits across multi-layer agent attacks, and none of them is building one from that starting point.** But claiming is free and the graph is not built. The honest verdict: **USP = real; moat = 0 today, credible in 12–24 months if Phase 2 (Atreides + Agentyc + entity graph + reproducible verifier) ships and one customer traverses the full chain.** The compounding data flywheel (incidents → catalog → benchmark → assurance evidence) is the durable prize, and it only starts after the graph exists. *(Commercial reality: zero external paying customers to date; pre-revenue solo founder; validated against reference target SupportBot).* Priority: landing Customer #1 > reproducible verifier > graph edges > benchmark; marketing copy should say nothing the runner and harness can't yet prove.

*Sources: NeuralTrust 2026 red-teaming platform review (Aug 2026); Safeguard.sh / Toolradar 2026 LLM red-teaming comparisons (Aug–Jun 2026); Promptfoo docs & repo (agent, MCP, tracing, OpenAI acquisition); internal `VISION.md`, `platform/README.md` (MVP status), `attack-catalog.md`, `gtm-strategy.md`. Claims marked *(unverified)* in the matrix were not independently confirmable from these sources.*