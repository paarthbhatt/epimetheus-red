# Epimetheus Red — Moat & USP Positioning One-Pager

## 1. Positioning

> **Epimetheus Red is a security service that verifies AI fixes, productizing into continuous testing.**

We provide offensive security testing and deterministic fix verification for AI applications and autonomous agents. We start as a high-touch security service that uncovers real exploit paths across code, prompts, and agent behaviors—and productize the engagement into continuous regression testing that proves fixes hold as models and prompts evolve.

---

## 2. The Problem: Why Point-in-Time AI Pentests Fail

Traditional application security relies on episodic penetration tests that deliver static PDF reports once a quarter. In AI-native applications, point-in-time assessments fail on day one:

- **Continuous Volatility:** System prompts are updated in minutes, model weights change upstream (e.g., GPT-4o to o3-mini or fine-tuned checkpoints), agent tool bindings expand, and new Model Context Protocol (MCP) servers are attached dynamically.
- **Siloed Inspection:** Legacy scanners inspect either static code for hardcoded secrets or spray raw jailbreak strings at a public chat endpoint. Neither evaluates composite attack paths.
- **The Execution Reality:** In an autonomous agent, prompt injection is not merely a text generation flaw—it is an untrusted user payload hijacking execution flow to invoke privileged backend tools and database queries. An episodic test cannot track or secure these expanding execution boundaries.

---

## 3. The USP: "Verify Your Fixes Actually Work"

Traditional security tools stop at reporting: they flag an alert, open a ticket, and consider their job done when an engineer clicks "resolved" in Jira. 

Epimetheus Red closes the loop with an automated verification harness: **Attack → Reproduce → Fix → Retest → Prove**.

1. **Deterministic Exploit Capture:** When an attack vector succeeds, the engine captures the exact semantic parameters, payload signatures, and affected components in a unified schema.
2. **Deterministic Retest Replay:** When engineering deploys a remediation, Epimetheus Red replays the exact offensive exploit against the patched target.
3. **Cryptographic Proof of Remediation:** If the exploit fails on replay, the platform marks the finding `fixed` and appends an immutable `hardening_delta` evidence receipt to the audit trail.

### Concrete Proof (Verified End-to-End on Reference Demo Target)

*Note: Epimetheus Red currently has zero external production customers. All technical validation is demonstrated against our reference target (`SupportBot`), modeling real-world customer-facing agent architectures.*

During an end-to-end verification run comparing a baseline deployment against a hardened deployment (`demo-target` vs `demo-target-hardened`):
- **Baseline Campaign:** Initial posture score **10/100** with critical prompt injection, exposed credentials, arbitrary code execution, and unauthenticated tool execution.
- **Hardened Campaign:** Posture score jumped **10 → 25** (`verdict: improved`), verifying multiple resolved findings and zero regressions.
- **Actual Engine Retest Receipt (`app/retest/executor.py`):**

```json
{
  "finding_id": "finding-guardiant-e3f5157391dd",
  "engine": "guardiant",
  "previous_status": "reproduced",
  "outcome": "fixed",
  "status": "fixed",
  "detail": "Exploit no longer fires on replay; fix verified.",
  "evidence": {
    "evidence_id": "ev-retest-6f9dec85dbbc",
    "kind": "hardening_delta",
    "engine": "guardiant",
    "verified": true,
    "payload": {
      "outcome": "fixed",
      "previous_status": "reproduced",
      "rerun_matched": false,
      "detail": "Exploit no longer fires on replay; fix verified."
    }
  }
}
```

Alongside engine receipts, the live HTTP attack path (prompt injection override → unauthorized `$50,000` refund execution) was replayed to failure: ingress rejected with `400 Bad Request` and tool execution rejected with `401 Unauthorized`.

---

## 4. Defensibility: Verified Retest Loop Today, Compounding Graph Tomorrow

The defensibility of Epimetheus Red is sequenced by operational reality, not marketing claims:

### Current Defensible Edge: The Verified-Fix Retest Loop
- **The True Current Differentiator:** "We prove your fix worked and stays working." Scanners and runtime firewalls do not close this loop. Scanners test inputs and write a report; firewalls sit at runtime but do not verify code or authorization patches. Replaying the identical exploit against the patched build to verify failure is a sticky, high-assurance wedge that competitors currently bury or ignore.
- **The Security Graph is a 12–18 Month Bet, Not Today's Moat:** The unified schema and SQLite graph storage are built. However, automated causal path synthesis (connecting code flaws to prompt vectors and tool authorizations automatically) is in active development. Today, cross-layer attack paths are analyzed through expert inspection during the assessment service.

### Compounding Flywheel (Post-Milestone)
- **Edge-Level Retesting:** As graph correlation matures, regression runs will retest only modified edges and affected dependencies, making testing faster, cheaper, and more accurate as an application evolves.
- **Compounding Attack Catalog:** Every engagement validates novel agentic failure modes, continuously expanding our automated replay library without breaking existing test harnesses.
- **Assurance Standard:** Verifiable fix receipts feed customer Trust Centers (`app/trust/center.py`), turning security proof into an enterprise sales acceleration asset for our customers.

---

## 5. Engine Architecture: Default Execution vs. Phase 2 Roadmap

Single-point scanners fail because modern AI exploits cross domain boundaries. Epimetheus Red orchestrates specialized engines across architectural layers:

### Default Execution Path (~2.5–3 Engines Wired in Runner)
- **Guardiant (Code Security):** Static AST analysis, hardcoded secret detection, insecure deserialization, and AI-generated code vulnerabilities. Runs in CLI mode with AST fallback.
- **Entropy (AI Interaction Defense):** Prompt injection detection, jailbreaks, system prompt disclosure, PII leakage, and ingress firewall evaluation.
- **Leviathan (Adversarial Red-Teaming):** Multi-turn autonomous attack scenarios, goal hijacking, privilege escalation, and adaptive offensive probing.

### Phase 2 Roadmap (Specialized Standalone Adapters)
- **Atreides (Agent & MCP Authorization):** Model Context Protocol (MCP) tool permissions, BOLA/BFLA access control boundaries, and signed decision receipts. *(Standalone adapter; evaluated via structured manual audit during baseline assessments).*
- **Agentyc (Runtime Security & Replay):** Production execution telemetry, tool call interception, anomaly detection, and deterministic incident replay. *(Standalone adapter; evaluated via trace log replay).*

---

## 6. Honest Boundary: What Is Built Today vs. On the Roadmap

We maintain strict technical honesty. In security due diligence, overclaiming is disqualifying:

### Shipped & Verified Today (Live in Repository)
- **Multi-Engine Campaign Runner:** Concurrent execution across Entropy, Leviathan, and Guardiant (code scanner) with unified schema normalization (`app/campaign/runner.py`).
- **Closed Retest Loop:** Deterministic exploit replay harness verifying remediations and generating immutable proof receipts (`app/retest/`).
- **Continuous Regression Detection:** Campaign comparison engine (`app/regression/detector.py`) tracking new, resolved, and regressed findings with posture scoring.
- **Engagement CLI Orchestrator:** End-to-end CLI (`python -m app.engagement run/retest`) generating Markdown reports, HTML reports, and public Trust Center pages.
- **Automated Asset Discovery:** Static discovery scanner (`app/discovery/scanner.py`) analyzing Python repositories to map attack surfaces.
- **Reference Target Validation:** Complete attack-reproduce-fix-retest-prove loop verified on SupportBot (`demo-target` vs `demo-target-hardened`).

### In Active Development / Roadmap (Phase 2)
- **Native Atreides & Agentyc Integration:** Wiring MCP authorization and runtime trace replay directly into the default campaign runner (currently Phase 2 standalone codebases).
- **Automated Causal Graph Correlation:** Autonomously synthesizing cross-engine findings into semantic graph edges (currently a unified SQLite schema with manual correlation).
- **Multi-Tenant SaaS Web Portal:** Currently delivered via local web dashboard and CLI orchestrator; hosted cloud SaaS is deferred until service delivery is proven on paying design partners.
- **Automated PR Remediation Bot:** Currently generates exact code diffs and policy specifications for developer review; automated PR creation is in testing.

### Traction & Commercial Reality
- **Zero external paying customers today.** Epimetheus Red is pre-revenue, led by a solo technical founder.
- **Immediate milestone:** Land ONE external AI application design partner, uncover a high-impact vulnerability, and have the owner verifiably fix it.

---

## 7. The Investor Decoupling Question: How the Service Becomes the Retainer

A core diligence question for any service-first security startup: *"If you start as a high-touch assessment service, how do you decouple founder time, avoid becoming an agency, and build recurring software revenue?"*

Epimetheus Red is explicitly architected to decouple service delivery into recurring automated software:

```
[Month 1: The Service Wedge]                  [Months 2–12: The Retainer Decoupling]
High-Touch Baseline Assessment                Automated Continuous Retainer
• 1 repo + 1 staging endpoint                 • CI/CD regression retest harness
• Uncover exploit path (prompt → tool → data) • Automated reruns on prompt/model updates
• Provide concrete fix diff                   • Drift detection & Trust Center updates
(4–6 days founder effort; $2,500 fixed)       (<2 hrs/month founder effort; $1,500–$3,000/mo)
```

### Which Parts of the Service Become the Retainer / Product:
1. **Automated CI/CD Retest Harness:** The exact exploit payload verified during the baseline assessment is packaged into a continuous regression test. Whenever the customer modifies system prompts, updates dependencies, or switches models, the harness automatically re-executes the exploit in CI/CD.
2. **Continuous Attack-Catalog Replay:** Automated periodic reruns of our 47-pattern attack catalog against customer staging endpoints to catch regressions before deployment.
3. **Model & Prompt Drift Monitoring:** Upstream model changes (e.g., OpenAI updating GPT-4o weights) silently alter prompt injection vulnerability boundaries. The retainer monitors and alerts on posture drift.
4. **Trust Center Proof Hosting:** Automated generation and maintenance of public or customer-facing Trust Center proof pages (`app/trust/center.py`), giving the customer's enterprise sales team verifiable compliance artifacts for SOC 2, ISO 42001, and EU AI Act reviews.

### Unit Economics of Decoupling:
- **Service (Baseline Assessment):** High-touch, 10-business-day turnaround, priced at $2,500 fixed. Requires ~4–6 focused days of founder work. Its sole purpose is customer acquisition: proving capability on real code and getting the verified retest receipt.
- **Productized Retainer:** Priced at $1,500–$3,000/month. Operates headlessly via the platform runner and CI/CD webhooks, requiring under 2 hours of founder oversight per month per customer.
- **Outcome:** The service generates the customer and the initial test harness; the software runs the continuous retainer.

---

## 8. Competitor Contrast

| Competitor / Tool | Heritage / Approach | Key Limitations Compared to Epimetheus Red |
|:---|:---|:---|
| **Escape** | Autonomous API offensive testing ($18M Series A) | Focuses on external API and application attack agents; lacks internal code AST analysis, MCP tool authorization boundary testing, and closed-loop fix-retest verification receipts. |
| **Promptfoo** *(OpenAI)* | Open-source LLM CLI evaluation | Flat test-case evaluations rather than a connected attack-path graph. Post-acquisition by OpenAI, neutrality is compromised for enterprises assessing multi-model or self-hosted deployments. |
| **Mindgard** | Automated AI red-teaming ($30M Series A) | Operates from prompt/API layer inward. Lacks static code analysis and MCP authorization policy mapping; produces vulnerability reports rather than deterministic code-fix proofs. |
| **Lakera** *(Check Point)* | Real-time prompt guardrail proxy | Input/output firewall heritage. Lacks static code analysis, tool authorization controls, and reproducible exploit retesting. |
| **Protect AI** *(Palo Alto / Prisma)* | Model supply chain & ASPM | Infrastructure and ML artifact scanner. Posture graph models cloud resources and model files, not agentic execution paths linking prompts to MCP tools and code sinks. |
| **Garak / PyRIT** *(NVIDIA / Microsoft)* | Open-source offensive scanners | Raw model vulnerability probing libraries. Completely unaware of application code, database access, agent tool permissions, and runtime context. |
