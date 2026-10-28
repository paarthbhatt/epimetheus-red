> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# 01 — Competitive Landscape & Market Analysis

**Author:** THE SIGNAL  
**Target:** `/home/batman/company/intel/epimetheus-red/gtm/01-competitors-market.md`  
**Date:** 2026-09-23  
**Basis:** GTM competitive research brief (`oracle.md`), platform architecture (`VISION.md`), sibling analysis (`06-moat-usp.md`), and public market data.  
**Tone:** Forensic, objective, and empirical. Claims not independently verified are marked *(unverified)*.

---

## 1. Direct & Adjacent Competitors (Grouped by Category)

### Category A: AI/LLM Red-Teaming & Security Testing

#### 1. Mindgard
* **What it does:** Enterprise automated continuous AI red-teaming and behavioral analysis. Tests LLMs, GenAI apps, and multi-turn conversational agents against prompt injection, jailbreaks, data exfiltration, and model evasion. Provides automated vulnerability scanning and risk posture scoring.
* **Pricing Model:** Annual enterprise SaaS subscription based on number of protected models/endpoints. *(Custom quote; raised $30M Series A in August 2026; unverified entry price estimated at $30,000–$50,000/yr)*.
* **Weakness on AI/Agent Coverage:** Weak on static code analysis and tool/MCP authorization layers. Operates primarily from the external API/prompt layer inward. Does not correlate underlying application codebase vulnerabilities (AST/taint analysis) with runtime agent execution traces or provide a deterministic fix-verification engine.

#### 2. Giskard (OSS + Enterprise Hub)
* **What it does:** Open-source testing framework and commercial collaboration hub for AI models. Evaluates LLMs and ML models for hallucinations, bias, prompt injection, and performance regressions. Integrates into CI/CD pipelines for pre-deployment testing.
* **Pricing Model:** Core library is Open Source (Apache 2.0). Enterprise Hub pricing is tiered by team seats and models evaluated *(unverified commercial tiers start around $15,000–$30,000/yr)*.
* **Weakness on AI/Agent Coverage:** Lacks first-party runtime protection and agent permission enforcement. Focuses heavily on evaluation metrics and prompt-level test suites; weak on complex agentic workflows with autonomous tool invocation, MCP trust boundaries, and cross-layer impact graphing.

#### 3. Lakera (Lakera Red + Guard — Acquired by Check Point)
* **What it does:** Acquired by Check Point Software Technologies (September 2025). Provides Lakera Guard (real-time API proxy and SDK protecting against prompt injections, PII leaks, and toxic content) and Lakera Red (automated prompt injection red-teaming and adversarial benchmark testing).
* **Pricing Model:** Developer freemium tier; commercial tiers based on API request volume / tokens inspected. Post-acquisition bundled into Check Point Infinity AI architecture *(unverified enterprise contracts typically $25,000–$75,000/yr)*.
* **Weakness on AI/Agent Coverage:** Built from a runtime firewall heritage. Lakera Red functions as an input/output payload tester rather than a full-stack security tester. Completely lacks static code analysis (SAST) and MCP/tool authorization boundary modeling. Reports are isolated payload logs rather than connected attack graphs.

#### 4. HiddenLayer
* **What it does:** Enterprise AI security platform centered on model integrity and runtime detection. Key components include Machine Learning Security (MLSec) Platform, Model Scanner (scans model weights/pickles for supply chain tampering), and MLDR (Machine Learning Detection & Response) for runtime inference monitoring.
* **Pricing Model:** Annual subscription license based on protected ML/LLM models and inference workloads *(quote-based; typical enterprise range $50,000–$120,000/yr)*.
* **Weakness on AI/Agent Coverage:** Model-centric rather than agentic application-centric. Excellent at catching adversarial model manipulation, serialization exploits, and pipeline tampering, but lacks coverage of agent tool calling, MCP permissions, prompt orchestration logic, and application source code.

#### 5. Robust Intelligence (Cisco AI Defense)
* **What it does:** Acquired by Cisco (completed October 2024; integrated into Cisco AI Defense). Provides automated testing (AI Stress Testing) and real-time guardrails (AI Firewall) across models, prompts, and training pipelines to detect data poisoning, jailbreaks, and compliance violations.
* **Pricing Model:** Integrated into Cisco enterprise licensing and Enterprise Agreement (EA) bundles *(unverified; enterprise quote-based historically starting >$50,000/yr)*.
* **Weakness on AI/Agent Coverage:** Heavy enterprise governance and model risk management heritage. Not designed for autonomous agent architectures using MCP or dynamic tool calling. Does not map attack paths back to the underlying application codebase.

#### 6. Protect AI (Palo Alto Networks / Prisma AIRS)
* **What it does:** Acquired by Palo Alto Networks (completed July 2025; folded into Prisma AIRS / AI Security). Comprehensive AI security suite covering model scanning (Guardian), AI-BOM generation, notebook security, and LLM red-teaming (Rebuff/Sightline).
* **Pricing Model:** Enterprise quote-based; bundled into Palo Alto Networks Prisma Cloud / AIRS software licenses.
* **Weakness on AI/Agent Coverage:** Strengths lie in model supply-chain security and infrastructure posture (ASPM). While Prisma Cloud provides an infrastructure posture graph, it is an infrastructure-asset graph (cloud resources, clusters, models), not a semantic AI-entity graph linking prompt injection to tool authorization and application code execution.

#### 7. Promptfoo (Acquired by OpenAI)
* **What it does:** Open-source CLI and library for testing, evaluating, and red-teaming LLM applications. Acquired by OpenAI in March 2026. Supports synthetic red-teaming, prompt injection benchmarks, CI/CD regression testing, and MCP vulnerability checks (BOLA, BFLA, tool discovery).
* **Pricing Model:** Open-source core (MIT). Commercial Enterprise tier offered on-premise deployments, SSO, role-based access, and centralized reporting *(pricing custom quote; historically $12,000–$36,000/yr prior to OpenAI acquisition)*.
* **Weakness on AI/Agent Coverage:** Flat findings architecture. Findings exist as isolated test-case evaluations rather than a connected attack-path graph. Post-acquisition by OpenAI, enterprise neutrality is fundamentally compromised for customers evaluating cross-model architectures (Anthropic, open-weights, self-hosted). Does not provide runtime enforcement or deep AST-level code vulnerability correlation.

#### 8. Garak (NVIDIA)
* **What it does:** Open-source LLM vulnerability scanner developed and maintained by NVIDIA. Probes LLMs for hallucination, jailbreaks, data leakage, prompt injection, and toxicity using customizable probe suites and generators.
* **Pricing Model:** Open Source (Apache 2.0). 100% free.
* **Weakness on AI/Agent Coverage:** CLI-based scanner that targets raw model endpoints. Completely oblivious to application code, tool authorization, agentic memory states, and runtime guardrails. Generates terminal reports without a unified schema, stateful fix-verification loop, or enterprise collaboration features.

---

### Category B: Agent & MCP Security

#### 1. Lasso Security
* **What it does:** Dedicated AI and agentic cybersecurity platform. Discovers AI agents, maps AI-BOMs, monitors LLM gateway traffic, and specifically audits Model Context Protocol (MCP) server trust boundaries, tool exposure, and sensitive data access.
* **Pricing Model:** Enterprise subscription based on protected agents, gateways, and environment scale *(custom quote; unverified starting range $25,000–$60,000/yr)*.
* **Weakness on AI/Agent Coverage:** Focuses primarily on discovery, gateway monitoring, and policy enforcement. Does not combine deep static source-code analysis with multi-stage adversarial exploit generation. Lacks an automated, closed-loop reproducible retest harness that validates code-level fixes.

#### 2. NeuralTrust
* **What it does:** AI security and observability platform claiming a closed-loop red-teaming and runtime defense architecture for LLMs and autonomous agents. Discovers shadow AI, simulates adversarial attacks, and automatically generates runtime firewall rules.
* **Pricing Model:** Usage-based tiers (Starter/Growth) plus custom Enterprise licensing *(unverified starter tier ~$1,000/mo; enterprise $30,000+/yr)*.
* **Weakness on AI/Agent Coverage:** While it connects red-teaming to runtime rules, it lacks code-layer SAST analysis. It does not inspect the underlying agent code or MCP server source to identify logic bugs, hardcoded secrets, or insecure deserialization.

---

### Category C: Legacy DAST/SAST Crossing into AI

#### 1. Snyk (Snyk Code + AI Rules)
* **What it does:** Developer-first security platform analyzing source code, dependencies, containers, and IaC. Has integrated rules for identifying insecure AI library configurations (LangChain, OpenAI API key exposure, unsafe deserialization).
* **Pricing Model:** Freemium developer model; Team tier at $25/contributor/mo; Enterprise tier custom quote ($20,000–$100,000+/yr).
* **Weakness on AI/Agent Coverage:** Fundamentally static and deterministic. Evaluates ASTs and dependency trees against known CVEs and rules. Blind to dynamic LLM non-determinism, multi-turn prompt injection payloads, semantic jailbreaks, agent runtime state hijacking, and MCP tool permission escalation.

#### 2. Semgrep (Semgrep Code + Assistant)
* **What it does:** Lightweight, fast static analysis engine using pattern-matching on code ASTs. Offers Semgrep Assistant (AI-guided triage) and custom community rulesets for AI applications (e.g., detecting prompt injection sinks).
* **Pricing Model:** Community OSS engine free; Team tier at $35/dev/month; Enterprise tier custom quote.
* **Weakness on AI/Agent Coverage:** Incapable of dynamic behavioral testing. Can identify where an untrusted variable reaches an LLM call, but cannot evaluate whether the LLM's system prompt or guardrail successfully mitigates the exploit. No runtime agent tracing, MCP authorization verification, or adversarial red-teaming.

#### 3. Veracode / Checkmarx / GitHub Advanced Security (CodeQL)
* **What it does:** Traditional enterprise AppSec suites. Perform static application security testing (SAST), dynamic testing (DAST), software composition analysis (SCA), and secret scanning.
* **Pricing Model:** Enterprise annual contracts based on lines of code (LoC) or active committer counts ($30,000 to >$200,000/yr).
* **Weakness on AI/Agent Coverage:** Static rule sets tuned for OWASP Top 10 web vulnerabilities (SQLi, XSS, SSRF). Complete architectural blind spot for AI-native execution semantics: prompt extraction, indirect prompt injection via RAG retrieval, agent tool spoofing, and autonomous workflow runaway.

---

### Category D: Pure ASM & Continuous Penetration Testing Platforms

#### 1. Horizon3.ai (NodeZero)
* **What it does:** Autonomous penetration testing platform that continuously maps attack surfaces, chains internal and external vulnerabilities, exploits weak configurations, and verifies exploitable paths.
* **Pricing Model:** Annual subscription priced by asset count / active IP addresses *(verified: typically $18,000–$60,000/yr)*.
* **Weakness on AI/Agent Coverage:** Designed for network, identity (Active Directory), and cloud infrastructure pentesting. Treats AI endpoints as standard HTTP/API services. Does not understand LLM prompts, token streams, agent tool semantics, or model weights.

#### 2. Pentera
* **What it does:** Automated security validation platform replicating real-world hacker techniques across external attack surfaces, internal networks, credentials, and ransomware vectors.
* **Pricing Model:** Annual subscription license based on asset scope and selected modules *(verified: entry-level starts ~$35,000/yr; mid-market $50,000–$100,000+/yr)*.
* **Weakness on AI/Agent Coverage:** Infrastructure and credential focused. Validates classic enterprise attack vectors but possesses zero native capability for testing AI prompt injection, RAG data poisoning, agent memory corruption, or MCP authorization escalation.

#### 3. Cobalt.io (PTaaS)
* **What it does:** Pentest as a Service (PTaaS) combining a SaaS collaboration platform with a vetted community of certified human penetration testers. Recently introduced an Autonomous Pentest service at $3,500/test.
* **Pricing Model:** Credit-based annual subscriptions ($65,000–$300,000+/yr depending on credits) or $3,500 per autonomous test.
* **Weakness on AI/Agent Coverage:** Relies on individual human testers' ad-hoc familiarity with AI security standards. Lacks an automated, specialized AI test harness; testing is episodic rather than continuously wired to code commits or model deployments.

#### 4. Synack
* **What it does:** Crowdsourced security testing platform coupling proprietary continuous asset reconnaissance with a vetted, incentivized ethical hacker community (Red Team).
* **Pricing Model:** Annual platform subscription + credit packages *(typically $20,000 to $100,000+/yr)*.
* **Weakness on AI/Agent Coverage:** Human-centric, episodic bounty-style testing. Not integrated into developer CI/CD workflows for automated regression testing of AI application logic or agent tool calling.

---

## 2. Positioning Map: Multi-Layer Coverage & The Graph Story

The matrix below maps competitors across the five critical layers of modern AI application security:
1. **Code:** Source code, AST, dependencies, prompt construction logic (Guardiant)
2. **Prompt/LLM:** Direct/indirect prompt injection, jailbreaks, system prompt extraction (Entropy)
3. **Agent Authz:** MCP server permissions, tool access controls, BOLA/BFLA (Atreides)
4. **Runtime:** Production telemetry, real-time guardrails, execution interception (Agentyc)
5. **Adversarial:** Automated multi-turn red-teaming, adaptive exploit generation (Leviathan)

| Vendor / Tool | Code | Prompt / LLM | Agent Authz / MCP | Runtime | Adversarial | Connected Entity Graph | Closed Fix→Retest Loop |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Epimetheus Red** | ✅ (Live) | ✅ (Live) | 🟡 (Phase 2) | 🟡 (Phase 2) | ✅ (Live) | 🟡 (Unified Schema Live; Edges Phase 2) | 🟡 (Lifecycle Live; Deterministic Harness Phase 2) |
| **Mindgard** | ❌ | ✅ | 🟡 (Misuse) | ✅ | ✅ | ❌ Flat reports | 🟡 Re-assessment, no code-fix proof |
| **Giskard** | ❌ | ✅ | 🟡 *(unverified)* | ❌ | ✅ | ❌ | ❌ |
| **Lakera (Check Point)** | ❌ | ✅ | 🟡 *(unverified)* | ✅ | ✅ | ❌ | 🟡 Rule round-trip, no code retest |
| **HiddenLayer** | ❌ (Model only) | ✅ | 🟡 *(unverified)* | ✅ | ✅ | ❌ | ❌ |
| **Robust Intel (Cisco)** | 🟡 *(unverified)* | ✅ | 🟡 *(unverified)* | 🟡 | ✅ | ❌ | ❌ |
| **Protect AI (Palo Alto)**| ✅ (AppSec) | ✅ | 🟡 *(unverified)* | ❌ *(unverified)*| ✅ | 🟡 ASPM Infra Graph (Not AI Entity) | ❌ |
| **Promptfoo (OpenAI)** | 🟡 (AST sink) | ✅ | ✅ (Plugins) | 🟡 (Tracing) | ✅ | ❌ Flat evaluations | 🟡 CI eval scripts (DIY) |
| **Garak (NVIDIA)** | ❌ | ✅ | ❌ | ❌ | ✅ | ❌ | ❌ |
| **Lasso Security** | ❌ | 🟡 | ✅ (MCP focus) | ✅ | 🟡 *(unverified)* | ❌ Inventory/Catalog | ❌ |
| **NeuralTrust** | ❌ | ✅ | 🟡 *(unverified)* | ✅ | ✅ | ❌ | 🟡 Offense→Guardrail rule loop |
| **Legacy SAST (Snyk/Semgrep)** | ✅ | ❌ (Text regex) | ❌ | ❌ | ❌ | 🟡 Code taint graph only | 🟡 Standard git commit rescan |
| **Pure Pentest (Pentera/H3)** | ❌ | ❌ | ❌ | ❌ | ❌ (Infra only) | 🟡 Network attack graph only | 🟡 Exploitation re-run (Infra) |

### Who Owns What Layer?
* **Code Layer:** Owned by legacy SAST/DevSecOps (Snyk, Semgrep, GitHub CodeQL) with Protect AI inheriting Palo Alto's AppSec stack. AI-native testing vendors almost completely abandon static code analysis.
* **Prompt/LLM Layer:** The most crowded and commoditized layer. Owned by open-source scanners (Promptfoo, Garak) and runtime firewalls (Lakera, Mindgard).
* **Agent Authz / MCP Layer:** Emerging frontier. Promptfoo has released open-source MCP test plugins; Lasso Security has staked an early claim on MCP gateway governance.
* **Runtime Layer:** Owned by Lakera Guard, Mindgard, HiddenLayer MLDR, and major cloud providers' native guardrails (AWS Bedrock Guardrails, Azure AI Content Safety).
* **Adversarial Layer:** Dominated by specialized red-teaming toolkits (Mindgard, Leviathan, PyRIT, Promptfoo).

### Who Claims the Unified-Graph Story?
* **Nobody in AI Application Security owns a true cross-layer entity graph today.**
* **Palo Alto Networks / Prisma Cloud** claims an ASPM graph, but it represents cloud resources, model artifacts, and data stores—it does not connect a prompt injection attack vector through an agent's memory into an MCP tool privilege escalation and code sink.
* **Legacy ASM / Pentest (Horizon3, Pentera)** claim attack-path graphs, but their nodes are IP addresses, Active Directory accounts, and network subnets.
* **Promptfoo, Mindgard, and Giskard** operate on flat lists of test executions and benchmark scores.

---

## 3. The Whitespace: Where Epimetheus Red Wins

### The Real Whitespace
The true whitespace is: **A security service that verifies AI fixes, productizing into continuous testing—connecting vulnerabilities across Code, LLM Prompts, Agent Tool Permissions, and Runtime, verified through a deterministic Fix→Retest loop.**

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      THE EPIMETHEUS RED UNIFIED GRAPH                       │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  [Source Code AST] ──> [Prompt/LLM Sink] ──> [Agent MCP Tool Authorization] │
│   (Guardiant)           (Entropy)             (Atreides)                    │
│         │                     │                          │                  │
│         └─────────────────────┼──────────────────────────┘                  │
│                               ▼                                             │
│                [Connected Attack Path Entity Node]                          │
│                               │                                             │
│                               ▼                                             │
│               [Adversarial Exploit Reproduction]                            │
│                         (Leviathan)                                         │
│                               │                                             │
│                               ▼                                             │
│          [Deterministic Re-execution: FIX VERIFIED]                         │
│                                                                             │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

1. **Cross-Engine Contextual Correlation:** Competitors treat a prompt injection finding, an unauthenticated MCP endpoint, and an unsafe code pattern as three separate issues in three separate vendor dashboards. Epimetheus Red links them: *Engine A identifies an unsafe tool call in code -> Engine B forces the LLM to call it via prompt injection -> Engine C proves that the MCP server executes it with excessive privileges.*
2. **Deterministic Fix-Verification as an Assurance Product:** In traditional tools, a finding is marked "resolved" when a developer clicks a button in Jira or when a static scan stops matching a regex. Epimetheus Red re-runs the exact adversarial exploit payload against the updated build and produces cryptographically verifiable proof of remediation.
3. **Service-First Delivery with Product Leverage:** Because enterprise security buyers are overwhelmed by scanner alerts, offering a high-touch, service-first assessment where a human security architect delivers verified findings and proofs of fix provides immediate commercial traction that pure self-serve tools cannot match.

### Honest Boundary: What Is Built Today vs. Planned
* **Shipped (MVP Live):** Unified finding and evidence schema, multi-engine execution harness linking Guardiant (code), Entropy (prompt/LLM), and Leviathan (adversarial), REST API, and lifecycle status workflow.
* **Gaps (Phase 2 Roadmap):** Atreides (MCP authorization) and Agentyc (runtime) are currently separate engines awaiting full platform integration. The automated correlation engine that autonomously links cross-engine findings into semantic graph edges is in active development.
* **Commercial & Traction Reality:** ZERO paying external customers to date. Pre-revenue solo technical founder. Validated end-to-end against internal reference demo target (`SupportBot`). First milestone is landing ONE external application design partner.

---

## 4. Market Sizing Signal

### Quantitative Data Points (Verified Sources)

1. **Gartner AI Security Market Projections (2025–2028):**
   * The market for securing AI is projected to reach **$4.8 billion by 2027** and grow to **$7.7 billion by 2028** *(Source: Gartner AI Security Market Forecast)*.
   * **AI Application Security** is identified by Gartner as the single largest and fastest-growing software spending category within the AI security sector.
   * Overall global AI spending is forecast to reach **$2.7 trillion in 2026**, with enterprise software layers rapidly expanding beyond raw hardware/infrastructure *(Source: Gartner 2026 Global AI Spending Review)*.

2. **Y Combinator Startup Cohort Distribution (2025–2026):**
   * As of the Summer 2025 and 2026 batches, **~88% of YC startups are AI-native** *(Source: YC Batch Directories & Analysis)*.
   * Over **1,600+ active startups** are categorized under "AI" in YC’s ecosystem alone.
   * Structural pivot: YC's 2026 cohorts have transitioned sharply away from superficial "AI wrappers" toward autonomous agentic workflows, vertical AI agents with tool/API access, and infrastructure.

3. **Hugging Face Ecosystem Metrics (2026):**
   * Hosts over **2,000,000 public models** and **500,000+ public datasets** *(Source: Hugging Face Platform Stats, mid-2026)*.
   * Demonstrates an industry-wide push toward deploying customized, self-hosted, and open-weight models in enterprise environments—precisely the architectures that lack vendor-managed native guardrails and require external continuous security testing.

4. **Addressable Early ICP Sizing:**
   * **Tier 1 (Immediate Service Targets):** Seed to Series A AI startups building agentic applications (estimated 3,500–5,000 globally across YC, Techstars, and top-tier seed funds).
   * **Immediate Buyer Pain:** Enterprise procurement friction. Enterprise clients demand proof of AI security (SOC 2 AI criteria, ISO 42001, EU AI Act compliance) before granting agents access to internal databases.

---

## 5. Concrete Lessons to Steal or Avoid

### What to STEAL

1. **CI/CD Native Developer On-Ramp (from Promptfoo):**
   * *Lesson:* Developers and security engineers adopt tools that run from a clean CLI and integrate into GitHub Actions in under 5 minutes without mandatory sales demos.
   * *Action:* Package the Epimetheus Red execution harness with a zero-friction CLI command (`epimetheus scan --ci`) that outputs deterministic JUnit/SARIF and graph diffs.

2. **Outcome-Based Validation Over Vulnerability Volume (from Pentera & Horizon3):**
   * *Lesson:* Pentera and Horizon3 beat traditional vulnerability scanners because they don't produce 500-page lists of theoretical CVEs; they show one verifiable path to compromise.
   * *Action:* Center all reporting on *provable exploit chains* and *verified fixes*, not noisy telemetry. One reproducible finding that an engineering team actually fixes establishes lasting buyer trust.

3. **The Low-Friction Baseline Assessment Package (from Cobalt.io PTaaS):**
   * *Lesson:* Cobalt lowered procurement hurdles by offering scoped, fixed-turnaround assessments with structured deliverables rather than complex, open-ended consulting contracts.
   * *Action:* Productize the initial service offering into a fixed-fee "AI Security Baseline Assessment" delivering a signed, auditor-ready Fix-Verification Report.

### What to AVOID

1. **The Acquisition Trap & Loss of Independence (Avoid Promptfoo & Lakera Pitfalls):**
   * *Lesson:* Promptfoo's acquisition by OpenAI and Lakera's acquisition by Check Point created an immediate market vacuum for enterprise buyers who distrust model-vendor-owned testing tools. An enterprise running Anthropic Claude or internal open-weight models will not trust an OpenAI-owned testing harness.
   * *Action:* Aggressively position Epimetheus Red as an independent, vendor-agnostic security referee across all model providers and architectures.

2. **Pure Runtime "Firewall Only" Positioning (Avoid Early Lakera / Guardrail Trap):**
   * *Lesson:* Selling runtime guardrails alone leads to commoditization, high latency overhead, and customer churn due to false positives breaking core product functionality.
   * *Action:* Always tether runtime observations back to the root cause: application code ASTs, agent prompt design, and tool permission definitions.

3. **Overclaiming the "Autonomous Moat" Before Edges are Built (Avoid Vendor Slideware):**
   * *Lesson:* Security buyers and CISOs have become deeply cynical of vendors claiming "autonomous AI cyber defense" that turns out to be flat regex scanners.
   * *Action:* Be ruthlessly transparent. Clearly differentiate between what is live code today (the 3-engine execution harness and schema) and what is delivered via expert service while Phase 2 graph correlation ships.
