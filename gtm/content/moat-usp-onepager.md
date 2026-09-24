# Epimetheus Red — Moat & USP Positioning One-Pager

## 1. Positioning

> **Epimetheus Red continuously attacks your AI application and verifies that your fixes actually work.**

We provide continuous security testing for AI applications and autonomous agents—connecting static code analysis, prompt injection defense, agent authorization, runtime execution, and adversarial red-teaming into a single evidence graph.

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

### Concrete Proof (Verified End-to-End on Reference Target)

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

## 4. The Moat: Connected Security Graph + Compounding Data

The long-term defensibility of Epimetheus Red rests on two compounding assets: the unified security graph and accumulated engagement telemetry.

### The Unified Security Graph
Competitors present flat lists of disconnected alerts. Epimetheus Red builds a typed, directed causal graph:

$$\text{Finding} \longrightarrow \text{Agent} \longrightarrow \text{Tool} \longrightarrow \text{Permission} \longrightarrow \text{Data} \longrightarrow \text{Business Impact} \longrightarrow \text{Attack Path} \longrightarrow \text{Evidence}$$

- **Contextual Linkage:** A prompt-injection finding in Entropy is linked directly to the tool authorization boundary in Atreides and the backend code sink in Guardiant.
- **Why It Is Hard to Copy:** Generating this graph requires deep native instrumentation across all five architectural layers. A competitor cannot build this with heuristic post-processing—every node and edge is backed by deterministic execution evidence.

### Compounding Flywheel
- **Edge-Level Retesting:** Because security state is tracked as a graph, regression runs retest only modified edges and affected dependencies, making testing faster, cheaper, and more accurate as an application matures.
- **Compounding Attack Catalog:** Every engagement validates novel agentic failure modes, continuously expanding our automated replay library without breaking existing test harnesses.
- **Assurance Standard:** Verifiable fix receipts feed customer Trust Centers (`app/trust/center.py`), turning security proof into an enterprise sales acceleration asset for our customers.

---

## 5. Five Specialized Engines vs. Single-Scanner Tools

Single-point scanners fail because modern AI exploits cross domain boundaries. Epimetheus Red runs five specialized engines in one unified campaign:

| Engine | Layer | Core Role in Campaign |
|:---|:---|:---|
| **Guardiant** | Code Security | Static AST analysis, hardcoded secret detection, insecure deserialization, and AI-generated code vulnerabilities. |
| **Entropy** | AI Interaction Defense | Prompt injection detection, jailbreaks, system prompt disclosure, PII leakage, and ingress firewall evaluation. |
| **Leviathan** | Adversarial Red-Teaming | Multi-turn autonomous attack scenarios, goal hijacking, privilege escalation, and adaptive offensive probing. |
| **Atreides** | Agent & MCP Authorization | Model Context Protocol (MCP) tool permissions, BOLA/BFLA access control boundaries, and signed decision receipts. |
| **Agentyc** | Runtime Security & Replay | Production execution telemetry, tool call interception, anomaly detection, and deterministic incident replay. |

---

## 6. Honest Boundary: What Is Built Today vs. On the Roadmap

We maintain strict technical honesty. We do not market slideware or unbuilt capabilities:

### Shipped & Verified Today (Live in Repository)
- **5-Engine Campaign Orchestrator:** Concurrent fan-out execution across Guardiant, Entropy, Leviathan, Atreides, and Agentyc with unified schema normalization.
- **Automated Asset Discovery:** Static discovery scanner (`app/discovery/scanner.py`) that analyzes repos to auto-generate attack-surface manifests.
- **Unified Security Graph:** SQLite-backed graph store populating typed components, tools, policies, permissions, and causal attack paths (`app/graph/`).
- **Closed Retest Loop:** Deterministic exploit replay harness verifying remediations and generating immutable proof receipts (`app/retest/`).
- **Continuous Regression Detection:** Campaign comparison engine (`app/regression/detector.py`) tracking new, resolved, and regressed findings with posture scoring.
- **Engagement CLI Orchestrator:** End-to-end CLI (`python -m app.engagement run/retest`) generating Markdown reports, HTML reports, and public Trust Center pages.

### On the Roadmap (Active Development)
- **Multi-Tenant SaaS Web Portal:** Currently delivered via local web dashboard and CLI orchestrator; multi-tenant hosted cloud is next.
- **Automated PR Remediation Bot:** Currently generates exact code diffs and policy specifications for developer review; automatic pull request creation is in testing.
- **Cross-Industry Posture Benchmark:** Anonymized comparative security index across AI stacks; requires dataset accumulation from ongoing production engagements.

---

## 7. Competitor Contrast

| Competitor / Tool | Heritage / Approach | Key Limitations Compared to Epimetheus Red |
|:---|:---|:---|
| **Escape** | Autonomous API offensive testing ($18M Series A) | Focuses on external API and application attack agents; lacks internal code AST analysis, MCP tool authorization boundary testing, and closed-loop fix-retest verification receipts. |
| **Promptfoo** *(OpenAI)* | Open-source LLM CLI evaluation | Flat test-case evaluations rather than a connected attack-path graph. Post-acquisition by OpenAI, neutrality is compromised for enterprises assessing multi-model or self-hosted deployments. |
| **Mindgard** | Automated AI red-teaming ($30M Series A) | Operates from prompt/API layer inward. Lacks static code analysis and MCP authorization policy mapping; produces vulnerability reports rather than deterministic code-fix proofs. |
| **Lakera** *(Check Point)* | Real-time prompt guardrail proxy | Input/output firewall heritage. Lacks static code analysis, tool authorization controls, and reproducible exploit retesting. |
| **Protect AI** *(Palo Alto / Prisma)* | Model supply chain & ASPM | Infrastructure and ML artifact scanner. Posture graph models cloud resources and model files, not agentic execution paths linking prompts to MCP tools and code sinks. |
| **Garak / PyRIT** *(NVIDIA / Microsoft)* | Open-source offensive scanners | Raw model vulnerability probing libraries. Completely unaware of application code, database access, agent tool permissions, and runtime context. |
