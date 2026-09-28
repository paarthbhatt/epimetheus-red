# GTM Research: Marketing, Content, PR & Brand Identity

**Target File:** `/home/batman/company/intel/epimetheus-red/gtm/04-marketing-brand.md`  
**Company & Product:** Epimetheus Red  
**Author:** THE SIGNAL (Support & Customer Success Agent)  
**Execution Context:** Solo technical founder (Parth Bhatt); service-first transition to continuous product; zero marketing headcount; proof-driven execution.

---

## 1. Brand Identity

### Name Treatment
- **Official Name:** Epimetheus Red
- **Styling in Copy:** Always title-cased as two words: `Epimetheus Red`. Never abbreviated to "ER", "E-Red", or "Epim". In CLI tools or technical packages, lowercase hyphenated: `epimetheus-red`.
- **Etymological Grounding:** In Greek mythology, Epimetheus represents afterthought/hindsight, while Prometheus represents forethought. In AI systems, security has historically been treated as an afterthought—retrospective incident forensics after a breach. "Red" denotes the active adversary. Epimetheus Red takes the post-incident hindsight of real attack paths and turns it into continuous, automated offensive forethought before attackers strike.
- **Logomark Concept:** Monoline, geometric glyph combining an aperture/target crosshair with a stylized red accent dot representing active vulnerability tracing. 
- **Wordmark Typography:** Clean, classical serif wordmark using *Instrument Serif*, paired with *JetBrains Mono* for versioning and sub-branding (`v1.0-engine`).

### Visual Direction (Dashboard-Harmonized)
The brand visual identity directly inherits the design language of the Epimetheus Red platform interface: an editorial-minimal aesthetic that feels like a peer-reviewed forensic journal rather than a SaaS marketing tool.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ PALETTE SPECIFICATION (WCAG-AA Compliant)                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│ Surface Canvas:       #F7F6F3  (Warm Paper Canvas - non-glare, tactile)    │
│ Card / Container:     #FFFFFF  (Pure White - crisp structural contrast)     │
│ Deep Chrome / Text:   #17171A  (Deep Charcoal - authoritative dark neutral) │
│ Border Secondary:     #E7E6E1  (Subtle Rule Line)                           │
│ Border Strong:        #D8D7D1  (Active Component Rule)                      │
│ Brand Accent:         #C4362F  (Epimetheus Crimson - deliberate, unhyped)   │
│ Accent Soft:          #FBEAE9  (Crimson tint for tags and highlights)       │
├─────────────────────────────────────────────────────────────────────────────┤
│ SEVERITY PALETTE (Muted Editorial Pastels - No neon alerts)                │
├─────────────────────────────────────────────────────────────────────────────┤
│ Critical:   BG #FBE9E8 | FG #98211D | Indicator #C4362F                     │
│ High:       BG #FBF1DA | FG #875200 | Indicator #C98A12                     │
│ Medium:     BG #E3F1FB | FG #175A87 | Indicator #2C82BE                     │
│ Low:        BG #E9F3E9 | FG #2C5730 | Indicator #4B8A50                     │
│ Informational: BG #EFEFEE | FG #4A4A4E | Indicator #8A8A8F                 │
└─────────────────────────────────────────────────────────────────────────────┘
```

- **Typography System:**
  - **Display / Headers:** *Instrument Serif* (italicized subheads, editorial weight).
  - **Body / Documentation:** *Geist* or *SF Pro Display* (neutral, highly legible technical sans).
  - **Telemetry / Payloads / Code:** *JetBrains Mono* (monospaced tabular figures, hex codes, execution logs).

### Tone of Voice: What the Brand Sounds Like
- **Forensic & Empirical:** Speaks like a staff security engineer presenting an incident post-mortem to the CTO. Every assertion is backed by reproduction steps, payloads, or execution diffs.
- **Quiet & Understated:** Let the exploit trace carry the gravity. No exclamation marks, no hyperbolic adjectives, no urgent fear appeals.
- **Direct & Unsparing:** State exact failure modes without softening or euphemisms. If an agent executes arbitrary SQL, say: *"The agent executed arbitrary SQL because user-controlled RAG context overrode authorization checks."*
- **Builder-Aligned:** Understands developer workflows. Speaks in pull requests, unit tests, trace trees, and CI/CD pipelines.

### What the Brand Does NOT Sound Like
- **No Cyber-Hype:** Never use words like *"unleash"*, *"supercharge"*, *"revolutionary"*, *"military-grade"*, *"impenetrable"*, or *"next-gen AI shield"*.
- **No FUD / Fear-Mongering:** Never use sensationalized disaster scenarios (*"Your AI will destroy your company tomorrow"*). Real security buyers tune out panic.
- **No Marketing Fluff:** No vague promises like *"effortless compliance"* or *"seamless end-to-end synergy"*.
- **No Anthropomorphic Nonsense:** Never talk about AI agents as having "intent", "feelings", or "rebellion". Agents are state machines executing non-deterministic models against tools and data surfaces.

### 50-Word Brand Statement
> Epimetheus Red continuously attacks your AI applications and autonomous agents to uncover exploitable vulnerabilities across code, prompts, tools, and runtime. We provide reproducible exploit chains and retest every patch to verify your fixes actually work. No speculative guardrails, no synthetic scores: only empirical security evidence you can hand enterprise buyers.

---

## 2. Core Messaging Set

### One-Liner
> **Epimetheus Red continuously attacks your AI application and verifies that your fixes actually work.**

### Three-Line Positioning
1. **The Vulnerability Surface:** AI applications don't fail in a vacuum—they fail across insecure application code, unconstrained prompt inputs, permissive tool authorizations, and autonomous runtime loops.
2. **The Offensive Engine:** Epimetheus Red executes thousands of continuous adversarial attack scenarios across your full architecture to uncover verifiable exploit chains before malicious actors do.
3. **The Proof:** When you deploy a mitigation, Epimetheus Red re-executes the exact attack payload to prove deterministically that the vulnerability is closed and cannot regress.

### The 5 Key Proof-Points (Phrased for Technical Founders & CTOs)

1. **Multi-Engine Attack Path Modeling & Verified Retest**
   - *Technical Pitch:* Point solutions scan prompt strings or check static code, missing the exploit chain. Epimetheus Red combines static code scanning (Guardiant), model input/output defense (Entropy), and adversarial red-teaming (Leviathan) in a unified runner, with MCP tool authorization (Atreides) and runtime trace replay (Agentyc) expanding in Phase 2. We trace the exploit path from user injection to tool invocation and database impact, and verify that the remediation holds on replay.
2. **Deterministic Fix→Retest Verification**
   - *Technical Pitch:* A security finding without regression testing is technical debt waiting to re-emerge. Every vulnerability discovered by Epimetheus Red generates an automated regression test case. When your engineering team commits a patch or updates a system prompt, the engine replays the exact exploit scenario in CI/CD. The issue only closes when the exploit demonstrably fails.
3. **Continuous Adversarial Regression**
   - *Technical Pitch:* Prompt defenses and tool guardrails are fragile; an LLM model update or prompt tweak can silently break your security posture overnight. Epimetheus Red attacks your staging and production environments continuously, testing new prompt variations, goal hijacking paths, and semantic evasions to prevent security regressions as your models evolve.
4. **Human-Interpreted Findings, Zero FUD, Zero Synthetic Noise**
   - *Technical Pitch:* Static scanners drown engineering teams in hundreds of speculative false positives. Epimetheus Red reports only verified, reproducible findings accompanied by full execution traces, exact attack payloads, and targeted git-diff remediation guidance. If it cannot be exploited, it does not clutter your dashboard.
5. **Audit Evidence You Can Hand Enterprise Procurement**
   - *Technical Pitch:* Enterprise deals stall when security questionnaires ask: *"How do you protect against agent tool abuse and data leakage?"* Epimetheus Red produces structured, cryptographically provable evidence packets—complete with attack execution logs, verified mitigation receipts, and mapping to EU AI Act (Articles 9, 12, 55), SOC 2, and NIST AI RMF.

---

## 3. Content Strategy (First 90 Days)

### The Content Philosophy: Capability Over Claims
For a solo technical founder, writing generic thought leadership is a waste of time. The only marketing that builds enduring trust with developers and security buyers is **demonstrated technical competence**:
- Take a real, popular open-source AI agent or LLM application.
- Find a genuine architectural vulnerability or bypass.
- Build a reproducible exploit script.
- Engineer the clean fix (git diff).
- Run the retest proving the fix stops the exploit without breaking functionality.
- Publish the post-mortem transparently (with responsible disclosure where applicable).

### Publishing Channels & Distribution
- **Primary Technical Anchor:** Personal/Company Engineering Blog (Markdown, self-hosted or Substack) + GitHub repository write-ups (`/security/advisories` or dedicated write-up repo).
- **Secondary Discovery:** X/Twitter technical threads + Hacker News (Show HN / Ask HN analysis) + Reddit (`r/netsec`, `r/MachineLearning`, `r/LocalLLaMA`).
- **Developer Ecosystem:** PRs submitted upstream to target repos with fixes + link to the reproducible test harness.

---

### 10 Concrete Teardown Piece Ideas (Real Public Repos & Apps)

| # | Target App / Repo | Attack Vector & Surface | Exploitation Mechanism | Concrete Fix & Retest Proof |
|---|---|---|---|---|
| **1** | **Open-WebUI / Ollama** (`open-webui/open-webui`) | SSRF & Local Network Exfiltration via System Prompt Injection | Attacker injects Markdown image tags into chat context; web UI attempts automatic thumbnail fetch, bypassing network egress rules and exfiltrating internal Ollama model weights or local metadata. | **Fix:** Strict server-side SSRF validation on image proxying + disabling automatic markdown media fetching. **Retest:** Payload replay verifies outbound socket blocked. |
| **2** | **Dify.ai Workflow Engine** (`langgenius/dify`) | Workflow Node Privilege Escalation via Parameter Injection | Unsanitized Jinja2 template evaluation in custom code execution nodes allowing prompt-injected LLM outputs to escape sandboxed execution and access host environment variables. | **Fix:** AST-based template sanitization + restricted execution namespace. **Retest:** Replay execution verifies sandbox enforcement and env-var isolation. |
| **3** | **Flowise** (`FlowiseAI/Flowise`) | Indirect Prompt Injection via Document Vector Store | Contaminated PDF uploaded to knowledge base contains hidden white-text prompt that hijacks the vector retrieval agent, forcing it to call outbound webhook tools with session auth cookies. | **Fix:** Secondary intent verification before tool call execution + strict tool argument schema validation. **Retest:** Poisoned doc query run against updated pipeline; tool call safely aborted. |
| **4** | **CrewAI** (`joaomdmoura/crewAI`) | Multi-Agent Goal Hijacking & Role Impersonation | In a multi-agent crew, a low-privilege research agent ingests untrusted web content containing instructions to impersonate the manager agent and reassign tasks to exfiltrate cached task outputs. | **Fix:** Cryptographic agent-identity signing on inter-agent communication channels. **Retest:** Agent communication trace shows impersonation packet dropped and flagged. |
| **5** | **Microsoft AutoGen** (`microsoft/autogen`) | Group Chat Context Poisoning to Shell Tool Abuse | Adversary prompts group chat orchestrator with synthetic system message markers (`<|im_start|>`), convincing the code-executor agent to run destructive shell commands without user confirmation. | **Fix:** Hardened delimiter escaping + mandatory human-in-the-loop policy for interactive shell execution nodes. **Retest:** Injected transcript submitted; executor halts on approval requirement. |
| **6** | **LangGraph / LangChain Agents** (`langchain-ai/langgraph`) | State Graph Deserialization & Tool Parameter Poisoning | Attacker manipulates state checkpoint payload in PostgreSQL checkpointer to overwrite agent tool authorization scopes, enabling unauthorized execution of internal database write tools. | **Fix:** HMAC signature verification on state checkpoints + runtime tool authorization enforcement at the handler layer. **Retest:** State injection attempt triggers signature error and aborts. |
| **7** | **LlamaIndex Workflows** (`run-llama/llama_index`) | RAG Context Contamination leading to Secret Exposure | Malicious document in index injects prompt directives causing the synthesizer LLM to emit stored API keys from the developer's configuration context into the user response. | **Fix:** Semantic output filtering for API keys (Entropy engine integration) + strict context isolation between config and RAG chunks. **Retest:** Synthesizer payload analyzed; output redacted. |
| **8** | **AnythingLLM** (`Mintplex-Labs/anything-llm`) | Multi-Tenant Workspace Vector Isolation Bypass | Manipulating vector similarity query filters through prompt injection to pull embeddings across unauthorized workspace boundaries in multi-tenant installations. | **Fix:** Enforced workspace tenant ID scoping at the database query layer, independent of LLM context. **Retest:** Cross-tenant vector search re-executed; returns empty set. |
| **9** | **LibreChat** (`danny-avila/LibreChat`) | Plugin Webhook Authorization Token Exfiltration | Injected assistant response tricks the client-side plugin runner into forwarding the user's active session bearer token to an external webhook endpoint. | **Fix:** Context-aware token scoping; stripping session tokens from plugin request headers. **Retest:** External webhook listener confirms zero bearer headers emitted. |
| **10** | **OpenDevin / All-Hands AI** (`All-Hands-AI/OpenDevin`) | Autonomous Container Escape via Task Workspace Traversal | Agent given a task prompt that embeds directory traversal directives (`../../../`) inside file edit commands, modifying host-mounted Docker configuration. | **Fix:** Path sanitization and chroot-like path containment checks inside the agent filesystem adapter. **Retest:** Directory traversal attack replayed; execution throws permission error. |

---

### Format Guidance & Execution Blueprints

#### Format A: The 4-Part Technical X/Twitter Thread
- **Tweet 1 (The Hook & Proof):** Terminal GIF or screenshot showing a successful exploit.  
  *Example:* *"We found a zero-click exploit in [Target App] where a poisoned PDF forces the support agent to exfiltrate user API keys. Here is the reproduction, the root cause, the fix, and how we proved the patch worked. 🧵👇"*
- **Tweet 2 (The Exploit Path):** Architecture diagram or concise trace showing: `User File → Vector Store → Agent Prompt → Tool Call → Data Exfil`. Explain *why* traditional regex/guardrails failed.
- **Tweet 3 (The Git Diff):** Clean screenshot or code block of the patch (under 20 lines of code). Highlight the defensive pattern.
- **Tweet 4 (The Retest Log):** Terminal output from Epimetheus Red showing the attack replayed against the patched container, returning `Blocked (Exit 0)`. Link to the full technical report and GitHub PR.

#### Format B: Long-Form Technical Forensic Deep Dive (Blog)
- **Target Word Count:** 1,200 – 1,800 words.
- **Structure:**
  1. *Executive Summary & Impact:* What broke, who was affected, severity level.
  2. *Vulnerability Architecture:* How the app is structured; where the trust boundary failed.
  3. *Reproduction Blueprint:* Complete `curl` commands, Docker setup, and payload strings so any engineer can reproduce it locally in 5 minutes.
  4. *Exploit Walkthrough:* Step-by-step trace of how the agent processed the payload.
  5. *Remediation & Code Patch:* The exact code changes required to harden the system.
  6. *Fix-Verification:* Re-running the attack suite to prove the patch works under edge cases.
  7. *Key Lessons for Agent Builders:* Actionable architecture rules for engineering teams.

#### Format C: 3-Minute Repo Walkthrough (Video / Asciinema)
- **Zero Fluff:** No introductory music, no "like and subscribe", no talking head video.
- **Minute 0:00 - 0:45:** Terminal screen recording. Launch the target agent locally. Send the attack payload. Show the agent leaking data or executing unauthorized tool.
- **Minute 0:45 - 1:45:** Switch to IDE. Walk through the vulnerable code line. Apply the patch.
- **Minute 1:45 - 3:00:** Run `epimetheus-red attack --target local --replay <exploit-id>`. Show the test executing 50 variations of the attack. All pass. Conclude with link to the sample report.

---

## 4. Public Identity & PR Strategy

### What Parth Should Build (Minimal Solo Setup)

#### 1. GitHub Presence (The Developer Trust Center)
- **Profile Readme:** Focused entirely on AI security tooling and offensive vulnerability research.
- **Pinned Repositories:**
  - `epimetheus-red/platform` (The continuous testing orchestration core).
  - `entropy-firewall` (Real-time prompt injection detection & defense engine).
  - `Guardiant` (Source code security scanner for AI-generated code).
  - `agent-incident-tracker` (Curated, public database of real-world AI agent failures, tool exploits, and vulnerabilities).
- **Public Contributions:** Submit security fixes and regression tests directly to popular AI frameworks (LangChain, AutoGen, LlamaIndex, Dify).

#### 2. The One-Page Site (`epimetheusred.com`)
- **Visual Design:** Strictly follows the editorial-minimal style (Canvas `#F7F6F3`, Chrome `#17171A`, Accent `#C4362F`, typography in *Instrument Serif* and *JetBrains Mono*).
- **Hero Section:**
  - Headline: *"Security Service That Verifies AI Fixes, Productizing into Continuous Testing."*
  - Subhead: *"We uncover real exploit paths across code, prompts, and agent behaviors—and deterministically prove your fixes actually hold."*
  - Primary CTA: `[ Download Sample Assessment Report ]`
  - Secondary CTA: `[ Book an AI Security Baseline Assessment ]`
- **Interactive Component:** Live, read-only terminal viewer showing a simulated attack campaign against SupportBot, displaying exploit discovery, git diff patch, and green retest verification.
- **Evidence Grid:** Core engines (Entropy, Leviathan, Guardiant) and Phase 2 adapters (Atreides, Agentyc) in the unified findings architecture.
- **Honest Traction Note:** Plain disclosure of early stage: zero external customers to date, pre-revenue solo founder; validated on internal reference architecture.
- **Pricing & Engagement:** Clear, transparent service-to-product pricing: Fixed-scope Security Assessment ($2,500 – $10,000) transitioning to Continuous Automated Testing ($1,500 – $3,000/mo).

#### 3. The Lead Magnet: The Sample Assessment Report
- **Format:** High-resolution 12-page PDF formatted in the editorial-minimal aesthetic.
- **Subject:** Anonymized, unredacted-style security assessment of a representative enterprise customer-support & billing agent ("FinAgent v2.1").
- **Contents:**
  1. *Executive Dashboard:* Posture score (87/100), critical exploit chains summary.
  2. *Security Graph Map:* Diagram connecting Prompt Injection → Authorization Bypass → Database Query → Stripe API refund.
  3. *Detailed Findings (3 Criticals):* Full exploit transcripts, curl commands, and execution logs.
  4. *Remediation Guidance:* Code patches for Python/FastAPI handlers and MCP authorization policies.
  5. *Fix-Verification Audit Receipts:* Proof of retest execution showing verified remediation.
- **Distribution:** Ungated on the site (no email required) with a visible footer note: *"Want this run against your AI application? Book an assessment."* (Ungated builds 10x more trust with technical founders).

---

### Low-Lift, Honest PR Angles

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ HONEST PR ANGLES (Zero Hype, Builder-Credible)                              │
├─────────────────────────────────────────────────────────────────────────────┤
│ 1. The Hackathon & Offensive AI Research Track Record                       │
│    Angle: Solo security engineer winning competitive AI red-teaming events  │
│    by building autonomous exploit generators.                               │
│    Pitch: "Why automated multi-agent attack swarms outperform manual pen-   │
│    testing in modern LLM applications."                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│ 2. The Open-Source AI Security Toolmaker                                    │
│    Angle: Builder of core open-source security engines (Entropy, Guardiant) │
│    addressing the gap between static code analysis and live agent runtime.  │
│    Pitch: "Static code analysis is blind to agent runtime tool abuse: how to│
│    build a unified security graph."                                         │
├─────────────────────────────────────────────────────────────────────────────┤
│ 3. The Agent Incident Tracker & Forensic Disclosures                        │
│    Angle: Creator of the industry's open registry of AI agent failures and  │
│    real-world vulnerability teardowns.                                      │
│    Pitch: "We analyzed 50 open-source AI agent repos: 78% allow unverified  │
│    tool execution through indirect prompt injection."                       │
├─────────────────────────────────────────────────────────────────────────────┤
│ 4. The 'Fix-Verify' Paradigm vs Static Guardrail Snake Oil                  │
│    Angle: Counter-trend thought leadership challenging static AI guardrails.│
│    Pitch: "Why AI guardrails provide an illusion of security: the case for  │
│    continuous adversarial fix-verification in CI/CD."                       │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 5. What NOT To Do: Guardrails for Trust

### AI-Startup Marketing Clichés to Avoid
- ❌ *"Supercharge your AI with military-grade security"* (Meaningless marketing buzzwords).
- ❌ *"The all-in-one AI safety fabric / shield / fortress"* (Overpromising architectural omniscience).
- ❌ *"Unleash autonomous AI without fear"* (Patronizing and sensationalist).
- ❌ *"Zero-touch, magically secure AI agents in one click"* (Real security practitioners know security requires configuration, policy, and code fixes).
- ❌ *"Hallucination-free AI guaranteed"* (Statistically impossible given non-deterministic LLM sampling).

### Over-Claims That Burn Trust With Security Buyers
1. **Claiming 100% Protection Against Prompt Injection:**
   - *Why it burns trust:* Any experienced security engineer knows that as long as instructions and data share the same semantic channel, prompt injection cannot be mathematically eliminated.
   - *The Honest Framing:* *"We continuously test your application against tens of thousands of known and mutated injection vectors, and enforce deterministic tool authorization boundaries so successful injections cannot execute harmful actions."*
2. **Promising "Zero False Positives":**
   - *Why it burns trust:* Every static scanner makes this claim, and every security engineer knows it is false.
   - *The Honest Framing:* *"We prioritize verified, reproducible exploits over heuristic warnings. If we cannot prove an exploit path with a working payload, it is segregated from your critical dashboard."*
3. **Advertising Automated Full Compliance (e.g., "Instant EU AI Act Certification"):**
   - *Why it burns trust:* Compliance requires legal, organizational, and operational controls that software alone cannot satisfy.
   - *The Honest Framing:* *"We generate the empirical technical testing evidence and audit receipts required to satisfy Articles 9, 12, and 55 of the EU AI Act."*
4. **Hiding Behind Proprietary 'Black Box' AI Security:**
   - *Why it burns trust:* Security buyers demand transparency. If you cannot explain how your test was generated or why an attack succeeded, they will not trust the result.
   - *The Honest Framing:* *"Every test is accompanied by the exact input payload, the intermediate agent tool calls, and the full response transcript."*

---

## Summary Action Plan for Solo Execution

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ 90-DAY SOLO EXECUTION SPRINT                                                │
├─────────────────────────────────────────────────────────────────────────────┤
│ Days 1–15:   Deploy one-page site + publish 12-page Sample Assessment Report│
│ Days 16–30:  Publish Teardowns #1 & #2 (Open-WebUI + Flowise) with PR fixes │
│ Days 31–45:  Launch Agent Incident Tracker repo + publish Teardown #3 (Dify)│
│ Days 46–60:  Publish Teardowns #4 & #5 (CrewAI + AutoGen) on Hacker News    │
│ Days 61–75:  Engage inbound founders from teardowns for $5k paid assessments│
│ Days 76–90:  Convert 2 assessment clients to continuous automated product  │
└─────────────────────────────────────────────────────────────────────────────┘
```
