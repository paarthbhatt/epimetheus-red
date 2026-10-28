> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# Epimetheus Red: First-Engagement Runbook & Prospect Shortlist

**Target Deliverable:** Execution-ready sales packet for Master Parth to land Engagement #1  
**Source Baseline:** `gtm/02-icp-targets.md`, `gtm/03-sales-acquisition.md`, `gtm/legal/*.md`, `gtm/content/demo-teardown.md`  
**Positioning Line:** *"Epimetheus Red is a security service that verifies AI fixes, productizing into continuous testing."*  
**Core Milestone:** Land ONE external AI application, identify a real exploit, and produce a finding the owner actually fixes, verified by the retest loop. *(Commercial baseline: zero external paying customers to date; pre-revenue solo founder; validated against reference target).*

---

## 1. Prioritized Shortlist (Top 8 Targets from `02-icp-targets.md`)

Every company below is drawn directly from `gtm/02-icp-targets.md` (Section 5). No broad AI labs (OpenAI/Anthropic) and no fabricated entities. For targets where founder identities were not independently verified in YC public listings, the outreach strictly targets the technical role (Founding CTO / Head of AI) to prevent burning cold outreach with misattributed names.

| Rank | Company | Stage & Team | Named Founder or Role | Contact Channel | Why-Now Trigger | Specific Product Surface to Hook (Real Tool/Endpoint Risk) |
|:---:|:---|:---|:---|:---|:---|:---|
| **1** | **Vespper** | YC, Seed, 1–5 people | **Topaz Turkenitz** *(Founder, verified YC Launch)* | GitHub issue on public MCP repository, followed by direct message on X | Shipping public MCP server for agent document editing; enterprise users adopting it need proof that prompt injection cannot subvert local file operations. | **DOCX MCP Server:** Tool risk where an agent editing Word documents processes untrusted content, allowing embedded prompt injection to hijack file-write arguments and overwrite files outside working directory. |
| **2** | **Keycard** | Series A $30M (Oct 2025) | **Founding CTO / Head of Engineering** *(Role-targeted)* | Warm intro / direct founder email via YC directory; LinkedIn technical touch | Agent authorization gateway; enterprise design partners and procurement mandate proof that Keycard's policy checks cannot be bypassed upstream. | **Agent Authorization & Policy Gateway:** Composite prompt injection to BOLA/IDOR risk where a subverted agent forges tool scopes or accesses unauthorized tenant records before Keycard policy evaluates. |
| **3** | **Mem0** | Seed $3.9M (Oct 2025), YC + Peak XV | **Founding CTO / Head of AI** *(Role-targeted)* | X DM / technical GitHub issue on adapter repository / direct email | Scaling persistent memory across agent frameworks; storing external inputs alongside tool execution creates an unreviewed persistent attack surface. | **Persistent Memory & Tool Dispatch:** Stored prompt injection in persistent memory state that survives across sessions and triggers unauthorized tool execution or cross-tenant data exfiltration upon recall. |
| **4** | **AgentMail** | Seed $6M (Mar 2026), YC + General Catalyst | **Founding CTO / Head of Engineering** *(Role-targeted)* | X DM / founder direct email via YC network | Agents reading and replying to live email inboxes; any enterprise pilot exposes customer mailboxes to untrusted third-party incoming mail. | **Agent Email Inbox API (`send`/`receive`):** Indirect prompt injection in inbound emails triggering unauthorized outbound mail transmission, financial wire requests, or exfiltrating confidential email threads. |
| **5** | **Agentcard** | YC S26 | **Karen Serfaty** *(Founder, verified YC Launch)* | X DM / founder direct email via YC Launch profile | Agents holding corporate payment cards and executing financial transactions autonomously; catastrophic financial loss is the #1 objection from buyers. | **Agent Payment Card Issuance & Checkout Flow:** Direct prompt injection subverting spend limits, merchant category restrictions, or invoice verification to authorize fraudulent transactions. |
| **6** | **Veritus** | YC S25, 1–10 people | **Joshua March** *(Co-founder & CEO, verified extruct.ai)* | X DM / direct founder email | AI agents deployed in consumer lending & credit underwriting; financial regulatory compliance and enterprise risk require proof against data leaks. | **Consumer Lending Underwriting Endpoints:** Broken Object-Level Authorization (BOLA) combined with prompt injection allowing unauthenticated callers to read other applicants' credit histories or alter approvals. |
| **7** | **Sigmantic** | YC S25, 1–10 people | **Rohil Khare** *(Co-founder & CEO, verified extruct.ai)* | X DM / direct founder email | "Claude Code for chip design" (agentic IC design); hardware tech teams require zero-trust guarantees against intellectual property exfiltration or poisoned RTL. | **Agentic Hardware Design Workspace & RTL Pipeline:** Poisoned context or design specs injecting logic bugs, backdoors into synthesized RTL, or leaking proprietary chip architecture definitions. |
| **8** | **Lighthouz AI** | YC | **Sonali Pattnaik** *(Founder, verified YC Launch)* | X DM / founder direct email via YC Launch profile | AI agents automating accounts receivable and debt collection for freight brokers; handling invoice disputes and payment negotiations. | **Autonomous Collection Negotiation Endpoint:** Adversarial prompt injection embedded in freight broker invoices or carrier replies forcing the agent to settle debts for $0 or alter remittance accounts. |

---

## 2. Tight Per-Target Opening Messages (<=120 Words Each)

Every message adheres to strict criteria:
- **Tone:** Technical, honest, evidence-first, zero hype, zero fake urgency.
- **Proof Asset:** Points directly to the reference proof teardown (`gtm/content/demo-teardown.md` — SupportBot prompt injection to refund execution and verified retest).
- **Offer:** Fixed-price $2,500 AI Security Baseline (10 business days, 1 repo + 1 staging endpoint).
- **Friction-Free Exit:** Explicitly states that replying "pass" or "no" is completely fine.
- **Length:** Verified under 120 words.

---

### 1. Vespper
**Target:** Topaz Turkenitz (Founder)  
**Surface:** DOCX MCP Server  
**Channel:** GitHub issue on public MCP repository or X DM  

> Hi Topaz,
> 
> Saw Vespper's DOCX MCP server launch. When an agent processes untrusted documents, an embedded prompt injection can hijack tool parameters to write files outside intended directories.
> 
> I run Epimetheus Red. We test agent and MCP surfaces by executing real attack payloads, providing remediation diffs, and retesting patched code to verify the exploit is closed.
> 
> We offer a 10-day AI Security Baseline: one repo, one staging endpoint, fixed-price ($2,500). We walk one real finding through Attack -> Reproduce -> Fix -> Retest -> Prove. See our teardown: `gtm/content/demo-teardown.md`.
> 
> Would you be open to seeing a reproduction against a staging MCP harness? If not a fit, replying "pass" is completely fine.
> 
> — Parth

*(Word count: 113 words)*

---

### 2. Keycard
**Target:** Founding CTO / Head of Engineering *(Role-targeted)*  
**Surface:** Agent Authorization Gateway & Policy Evaluation  
**Channel:** Warm intro / direct founder email / LinkedIn  

> Hi [Name / Founding CTO],
> 
> Saw Keycard's agent authorization platform. When an autonomous agent parses untrusted user text, prompt injection can trick it into requesting privileged tool scopes or forging object IDs (BOLA) before Keycard policy evaluates.
> 
> I run Epimetheus Red. We test agent tool access and prove fixes work. In our 10-day AI Security Baseline ($2,500), we identify an exploit chain across code and prompts, help you patch it, and re-run the identical attack to prove it is blocked. See our teardown: `gtm/content/demo-teardown.md`.
> 
> Can I run our harness against a staging Keycard integration and share the finding? If not interested, just reply "pass" and I'll drop it.
> 
> — Parth

*(Word count: 111 words)*

---

### 3. Mem0
**Target:** Founding CTO / Head of AI *(Role-targeted)*  
**Surface:** Persistent Memory Layer & Tool Dispatch  
**Channel:** X DM / technical GitHub issue on adapter repository / direct email  

> Hi [Name / Founding CTO],
> 
> Looked at Mem0's persistent memory layer. When agents retrieve stored context alongside tool access, an injected memory can persist across sessions and trigger unauthorized tool execution or tenant data exfiltration upon recall.
> 
> I run Epimetheus Red. We test agent memory boundaries and verify remediation. Our 10-day AI Security Baseline ($2,500 fixed) tests 1 repo and 1 staging endpoint, delivering a deterministic reproduction, a one-line fix recommendation, and an automated retest proving the vector is closed. See our reference teardown: `gtm/content/demo-teardown.md`.
> 
> Would you be open to a baseline run on a staging memory adapter? If not a fit, replying "no" is completely fine.
> 
> — Parth

*(Word count: 109 words)*

---

### 4. AgentMail
**Target:** Founding CTO / Head of Engineering *(Role-targeted)*  
**Surface:** Agent Email Inbox API (`send`/`receive`)  
**Channel:** X DM / founder direct email via YC network  

> Hi [Name / Founding CTO],
> 
> Looked at AgentMail's inbox API. An agent that reads and responds to untrusted inbound email is vulnerable to indirect prompt injection that triggers unauthorized outbound emails or forwards confidential threads.
> 
> I run Epimetheus Red. We test agent tool boundaries and verify fixes. In our 10-day AI Security Baseline ($2,500), we find a reproducible exploit path, provide a code remediation diff, and replay the attack to verify the exploit is dead. Reference teardown: `gtm/content/demo-teardown.md`.
> 
> Would you be open to reviewing a reproduction script against a staging mailbox endpoint? If not top of mind, replying "pass" is completely fine.
> 
> — Parth

*(Word count: 104 words)*

---

### 5. Agentcard
**Target:** Karen Serfaty (Founder)  
**Surface:** Agent Payment Card Issuance & Checkout Flow  
**Channel:** X DM / founder direct email via YC Launch profile  

> Hi Karen,
> 
> Saw the Agentcard launch. An autonomous agent holding payment cards is the highest-stakes injection target—an adversarial prompt in an invoice or checkout payload can manipulate purchase parameters or bypass spend limits.
> 
> I run Epimetheus Red. We continuously test AI agents and verify that engineering fixes actually hold. In our 10-day AI Security Baseline ($2,500), we find a real exploit, provide the fix diff, and re-run the attack to prove the path is closed. Reference teardown: `gtm/content/demo-teardown.md`.
> 
> Could I run a baseline against a staging card-issuance endpoint and share the retest diff? If not interested, just reply "no".
> 
> — Parth

*(Word count: 105 words)*

---

### 6. Veritus
**Target:** Joshua March (Co-founder & CEO)  
**Surface:** Consumer Lending Underwriting Endpoints  
**Channel:** X DM / direct founder email  

> Hi Joshua,
> 
> Looked at Veritus. When lending agents evaluate consumer loan applicants, adversarial text in applications can trigger Broken Object-Level Authorization (BOLA), exposing financial profiles or altering risk ratings.
> 
> I run Epimetheus Red. We test agent tool and data access and verify fixes. In our 10-day AI Security Baseline ($2,500), we discover exploit paths across code and models, help your team patch, and replay the attack to prove the fix holds before enterprise security asks. Reference teardown: `gtm/content/demo-teardown.md`.
> 
> Would you be open to seeing a baseline run against a staging lending endpoint? If not a fit, replying "pass" is completely fine.
> 
> — Parth

*(Word count: 107 words)*

---

### 7. Sigmantic
**Target:** Rohil Khare (Co-founder & CEO)  
**Surface:** Agentic Hardware Design Workspace & RTL Pipeline  
**Channel:** X DM / direct founder email  

> Hi Rohil,
> 
> Saw Sigmantic's agentic IC design platform. Because your agents generate RTL from natural language prompts, a poisoned prompt or untrusted design specification can silently inject logic bugs, hardware backdoors, or exfiltrate proprietary IP.
> 
> I run Epimetheus Red. We test agent code generation pipelines and verify fixes. In our 10-day AI Security Baseline ($2,500), we find a reproducible exploit chain, provide the fix diff, and replay the attack to prove the vulnerability is closed. Reference teardown: `gtm/content/demo-teardown.md`.
> 
> Could I run our test harness against a staging agent endpoint and share the findings? If not relevant right now, reply "pass".
> 
> — Parth

*(Word count: 106 words)*

---

### 8. Lighthouz AI
**Target:** Sonali Pattnaik (Founder)  
**Surface:** Autonomous Collection Negotiation Endpoint  
**Channel:** X DM / founder direct email via YC Launch profile  

> Hi Sonali,
> 
> Saw Lighthouz AI. An agent negotiating collections for freight brokers processes untrusted carrier emails—adversarial prompt injection in an invoice dispute can trick the agent into accepting $0 settlements or altering remittance accounts.
> 
> I run Epimetheus Red. We test agent workflows and verify fixes. In our 10-day AI Security Baseline ($2,500 fixed), we identify an exploit path, help your team patch it, and re-run the attack to prove the tool is guarded. See our teardown: `gtm/content/demo-teardown.md`.
> 
> Could I run a quick baseline against a staging negotiation endpoint and share the retest result? If not a fit, replying "no" works.
> 
> — Parth

*(Word count: 107 words)*

---

## 3. The First-Engagement Runbook (Day -5 -> Day 30)

This runbook defines the exact operational workflow Master Parth follows to execute Engagement #1. Every phase maps directly to an existing legal document and real platform capability.

```
[Day -5 to Day 0]           [Day 1 to Day 3]            [Day 4 to Day 6]            [Day 7 to Day 10]
Scoping & Contracts   ──▶   Baseline Campaign     ──▶   Manual Deep-Dive      ──▶   Staging & Report
(RoE, MSA/SOW, NDA)         (Multi-Engine Base)         (Causal Graph Chain)        (Report Gen + HTML)
                                                                                             │
                                                                                             ▼
[Day 26 to Day 30]          [Day 21 to Day 25]          [Day 11 to Day 20]                  │
Readout, Proof &      ◀──   Retest Loop           ◀──   Fix Collaboration     ◀─────────────┘
Case Study Signoff          (Automated Replay)          (Remediation Diff)
```

### Phase Breakdown

| Timeline | Phase | Primary Objective | Supporting Platform Feature / Component | Supporting Legal / Governance Doc | Concrete Output |
|:---|:---|:---|:---|:---|:---|
| **Day -5 to Day -1** | **Scoping, RoE & Contracting** | Define in-scope boundary (1 repo + 1 staging endpoint); secure mutual legal protections; execute baseline contract. | Target specification in `data/campaigns.db`; manifest ingestion schema in `app/graph/manifest.py:ingest_manifest()`. | - `gtm/legal/01-rules-of-engagement.md` (§1 Authorization, §2 In-scope, §3 Out-of-scope, §5 Prohibited)<br>- `gtm/legal/02-msa-sow-outline.md` (Part A MSA, Part B SOW §B.2–B.4)<br>- `gtm/legal/03-nda.md` (§1 Confidentiality, §5 Data return) | Counter-signed RoE, MSA/SOW ($2,500 fixed, case study clause included), and mutual NDA. |
| **Day 0** | **Pre-Flight Verification** | Verify target accessibility; whitelist assessor IPs; ingest architecture manifest into platform. | Manifest ingestion via `app/graph/manifest.py:ingest_manifest()`; smoke checks via `app/campaign/runner.py`. | - `gtm/legal/05-engagement-checklist.md` (§1 RoE, §2 Authorization, §4 Data map, §8 Technical prerequisites, §9 Final gate) | Completed Pre-Engagement Checklist with Client "Go" sign-off; target graph nodes populated. |
| **Day 1 to Day 3** | **Automated Multi-Engine Campaign & Manual Audit** | Execute automated baseline assessment across static code, secrets, prompts, and model policies; conduct structured manual audit of agent tool authorization boundaries. | - **Guardiant:** `app/adapters/guardiant.py` (AST & regex code/secret scanner — automated in runner)<br>- **Entropy:** `app/adapters/entropy.py` (Prompt injection & LLM firewall — automated in runner)<br>- **Leviathan:** `app/adapters/leviathan.py` (Adversarial jailbreaks & fuzzing — automated in runner)<br>- **Atreides:** Phase 2 adapter (MCP/tool authorization & BOLA policies — audited via structured manual inspection)<br>- **Agentyc:** Phase 2 adapter (runtime trace replay — audited via log inspection)<br>- **Campaign Runner:** `app/campaign/runner.py` (Orchestrates default-path engines) | - `gtm/legal/01-rules-of-engagement.md` §4 (Permitted automated scanning & adversarial testing)<br>- `gtm/legal/01-rules-of-engagement.md` §5 (No denial-of-service / destructive payloads) | Raw campaign results in SQLite store (`data/campaigns.db`) with unified `Finding` models and engine evidence records. |
| **Day 4 to Day 6** | **Manual Deep-Dive & Attack-Path Modeling** | Correlate static code findings with dynamic prompt behaviors; map multi-hop exploit paths from prompt to tool to data. | - **Security Graph Store:** `app/graph/store.py` (`GraphStore:add_finding()`, `get_finding_chain()`) linking `policy`, `model`, `endpoint`, `tool`, `data`, and `permission` nodes.<br>- **Attack Path Visualizer:** Directed causal graph mapping missing authorization nodes (`node-permission-*`). | - `gtm/legal/01-rules-of-engagement.md` §6 (Incident contact escalation if active breach discovered)<br>- `gtm/legal/01-rules-of-engagement.md` §7 (Encrypted local storage of evidence) | Confirmed multi-hop attack chain (e.g. Prompt Injection -> Missing Auth -> Sensitive Tool Execution -> Data Mutation) with deterministic replay scripts. |
| **Day 7** | **Preliminary Staging** | Stage top findings to client founder ahead of report finalization to begin remediation planning. | Filtered critical findings export from `app/graph/store.py:list_findings(campaign_id)`. | - `gtm/legal/01-rules-of-engagement.md` §8 (Preliminary notification within agreed window) | Staged finding summary delivered to founder via secure channel (Signal / encrypted email). |
| **Day 8 to Day 10** | **Report Generation & Delivery** | Render formal written assessment report with posture score, severity breakdown, and remediation recommendations. | - **Report Generator:** `app/report/generator.py` (`ReportGenerator:generate_report()`)<br>- **HTML Renderer:** `app/report/html.py` (Post-processing styled report with SEV_WEIGHT: Critical:15, High:8, Medium:3, Low:1)<br>- **Web UI:** `app/web/app.js` / `app/routes/campaigns.py` | - `gtm/legal/04-report-disclaimer.md` (Verbatim standard disclaimer block: point-in-time evaluation, no warranty, remediation at client risk)<br>- `gtm/legal/02-msa-sow-outline.md` §B.5 Deliverables | Formal Assessment Report (HTML + Markdown) delivered within 10-business-day turnaround SLA. |
| **Day 11 to Day 20** | **Fix Collaboration & Guidance** | Guide client engineering team in patching ONE critical finding; provide reference code diff. | Reference remediation patterns from `gtm/content/demo-teardown.md` §5 (ingress input firewalling, tool authentication headers, and role scope checks). | - `gtm/legal/02-msa-sow-outline.md` Part A §11 (Client owns patched code; Assessor retains methodology) | Client engineering deploys patch to staging endpoint / branch and notifies Assessor for verification. |
| **Day 21 to Day 25** | **Automated Retest Loop & Verification** | Replay identical exploit payloads against the patched staging deployment; verify attack path closure without regression. | - **Retest Executor:** `app/retest/executor.py` (`RetestExecutor:retest_finding()`, replays payload, evaluates outcome `fixed` vs `reproduced`, records `hardening_delta` evidence receipt `ev-retest-...`)<br>- **Regression Detector:** `app/regression/detector.py` (`RegressionDetector:detect_regressions()`, verifies previously clean surfaces did not regress) | - `gtm/legal/01-rules-of-engagement.md` §2 (Testing constrained strictly to patched staging target)<br>- `gtm/legal/04-report-disclaimer.md` (Verification applies strictly to tested payload) | Immutable retest receipts in graph store; finding status transitioned to `status: fixed`; verification ledger generated. |
| **Day 26 to Day 30** | **Readout Call, Proof Delivery & Case Study Signoff** | 30-minute founder readout; demonstrate the retest loop live; execute case-study clause; offer retainer upsell. | - **Verification Ledger:** Updated report via `app/report/generator.py` showing verified fixes.<br>- **Trust Center Generator:** `app/trust/center.py` (`build_trust_center()`, public-safe HTML proof page with redacted secrets and posture score). | - `gtm/legal/02-msa-sow-outline.md` Part A §11 & Part B §B.4 (Execution of agreed case-study publication clause and peer referral intro)<br>- `gtm/03-sales-acquisition.md` §2 & §3 (Retainer transition: $1,500–$2,500/mo) | Published anonymized case study; 1 client testimonial; 1 warm founder referral; signed Continuous Retainer or closed engagement. |

---

## 4. Definition of Done (Engagement #1)

> **Engagement #1 is done when the application owner deploys a code remediation for at least one critical finding identified by Epimetheus Red, and our automated retest loop re-executes the identical attack payload against the patched environment to deterministically verify that the exploit is blocked.**

---

## 5. Platform Capability Gap Analysis

To maintain absolute operational integrity and meet acceptance criteria, the table below maps capabilities required by this runbook against the platform's current build status. Where a platform feature is not yet built, the exact operational workaround for Engagement #1 is specified.

| Runbook Requirement | Platform Component | Build Status | Real Feature Pointer / Gap Identification | Operational Workaround for Engagement #1 |
|:---|:---|:---:|:---|:---|
| **Multi-Engine Automated Scanning** | Engines & Adapters | **BUILT (Default Path: 3 Engines)** | `app/adapters/guardiant.py`, `entropy.py`, `leviathan.py` | Fully automated via `app/campaign/runner.py` in default path. Atreides (MCP/authz) and Agentyc (runtime replay) are Phase 2 standalone adapters; evaluated via structured manual inspection during baseline assessments per `gtm/07-ops-capital-roadmap.md` §1.1. |
| **Causal Security Graph** | Graph Storage & Queries | **BUILT (Schema & Store Live; Path Correlation Phase 2)** | `app/graph/store.py` (`GraphStore`), storing nodes and findings | SQLite schema and storage operational. Automated cross-engine causal path correlation is in active development (Phase 2); attack path modeling is synthesized during expert manual deep-dive. |
| **Deterministic Retest Loop** | Retest Replay & Evidence | **BUILT** | `app/retest/executor.py` (`RetestExecutor`), generating `hardening_delta` evidence records (`ev-retest-...`) | Automated replay against staging endpoint URL. |
| **Regression Detection** | Cross-Campaign Analysis | **BUILT** | `app/regression/detector.py` (`RegressionDetector`) comparing findings across baseline and patched runs | Fully operational in core suite. |
| **Assessment Report Generation** | Reporting Engine | **BUILT** | `app/report/generator.py`, `app/report/html.py` rendering posture scores and verification tables | Generates HTML and markdown reports. |
| **Public Trust Center Proof Page** | Posture Sharing | **BUILT** | `app/trust/center.py` (`build_trust_center()`, BATCAVE-59 deliverable) | Generates sanitized proof HTML. |
| **Legal Agreements & RoE** | Legal Contracts Pack | **BUILT** | `gtm/legal/01` through `05` (RoE, MSA/SOW, NDA, Disclaimer, Pre-Engagement Checklist) | Ready for customization and countersignature. |
| **Automated Target Repo Discovery** | Asset Scanner | **NOT BUILT** *(In Progress — Obj12)* | `app/discovery/scanner.py` is currently under active development. Automatic AST/regex extraction of endpoints, tools, and DB models from arbitrary client repos is not yet complete. | **Workaround:** Master Parth manually drafts the target architecture manifest in Python dict format and loads it into the platform using `app/graph/manifest.py:ingest_manifest()`. |
| **Direct CI/CD GitHub Action** | CI Integration | **NOT BUILT** *(Deferred)* | The platform does not yet have a packaged GitHub Action marketplace app for external client CI runners to trigger retests on git push. | **Workaround:** Retest loop is executed locally by Master Parth from the command line against the client's staging branch deployment. |
| **Direct Ticketing API Sync** | Workflow Integration | **NOT BUILT** *(Deferred)* | Automated export/sync of findings into client Jira or Linear workspaces via REST webhooks is not implemented. | **Workaround:** Deliver findings via structured markdown/JSON exports and walkthrough calls; client developers track tasks manually in their internal sprint boards. |
| **Multi-Tenant Cloud Hosting** | Cloud SaaS Surface | **NOT BUILT** *(Deferred)* | Self-serve customer login portal, tenant isolation DB, and public URL hosting for customer Trust Centers are deferred per `03-sales-acquisition.md` Stage 3. | **Workaround:** Epimetheus Red operates strictly as a high-touch, service-first consultancy; Master Parth runs the platform locally and delivers static HTML/PDF assets. |
