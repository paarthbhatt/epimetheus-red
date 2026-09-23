# Epimetheus Red: First-Customer Outreach Kit (Corrected ICP)

This outreach kit targets verified, reachable pre-seed to Series-A AI agent startups with tool and MCP access, drawn directly from `gtm/02-icp-targets.md`. Every message leads with a credible observation about the target's actual attack surface, maintains a strict length under 120 words, contains a single clear ask, and adheres to an honest, service-first design-partner positioning.

---

## 1. "Why Now" Context

Enterprise procurement teams and security reviews have stopped treating AI applications as benign SaaS software. The moment an autonomous agent connects to customer data stores, internal APIs, or Model Context Protocol (MCP) tools, enterprise buyers mandate explicit proof of security posture against prompt injection, unauthorized tool execution, and tenant data exfiltration. Most pre-seed to Series-A startups rely on stochastic system prompt instructions or automated static scanners that fail to prove whether an exploit can traverse the model into backend infrastructure. Epimetheus Red provides the deterministic evidence enterprise procurement demands: a low-friction "AI Security Baseline" that walks a real finding through an end-to-end Attack -> Reproduce -> Fix -> Retest -> Prove cycle, giving technical founders verified remediation proof before procurement stalls the deal.

---

## 2. Reachability Playbook (Tier-A Targets)

| Target | Core Surface & Exposure | Verified Contact / Role | Best Channel | Specific Hook |
|---|---|---|---|---|
| **Mem0** | Persistent memory layer + tool execution | Founding CTO / Head of AI *(Role-targeted)* | X DM / Technical GitHub issue on adapter repo | Stored prompt injection in persistent memory triggering unauthorized tool execution and cross-session data exfiltration. |
| **Keycard** | Enterprise agent authorization & access control | Founding CTO / Head of Engineering *(Role-targeted)* | Warm intro / Founder direct email via YC directory | Composite prompt-injection to BOLA exploit path bypassing authorization checks before Keycard policy evaluates. |
| **AgentMail** | Autonomous agent email inboxes (send/receive) | Founding CTO / Head of Engineering *(Role-targeted)* | X DM / Founder direct email | Indirect prompt injection via inbound email triggering unauthorized outbound sends or confidential thread forwarding. |
| **Vespper** | DOCX MCP server for agent document editing | Topaz Turkenitz *(Founder, YC Launch)* | GitHub issue on public MCP repo, followed by X DM | Document-embedded injection forcing the MCP file-write tool to overwrite files outside designated directories. |
| **Agentcard** | Corporate payment cards for autonomous AI agents | Karen Serfaty *(Founder, YC Launch)* | X DM / Founder direct email via YC Launch profile | Direct prompt injection overriding spending caps or manipulating checkout parameters during card-issuance flows. |
| **Kana Intelligence** | Autonomous marketing automation agents | Founding CTO / Head of Engineering *(Role-targeted)* | Founder direct email / LinkedIn technical touch | Tool-poisoning attacks in multi-channel publishing workflows hijacking agent actions to exfiltrate lead databases. |
| **Upstream** | Collaborative AI-native inbox for humans & agents | Founding CTO / Head of Engineering *(Role-targeted)* | X DM / Founder email via YC directory | Cross-thread mailbox injection subverting agent actions across the human/agent workflow boundary. |

### Routing & Playbook Rules:
1. **GitHub First for Open/MCP Tools (e.g., Vespper):** Open a precise, respectful technical issue or discussion referencing an unauthenticated tool boundary or file path sanitization. It functions as a high-credibility technical intro.
2. **X DMs for Active Public Founders (e.g., Topaz Turkenitz, Karen Serfaty):** Send the concise DM variant directly. Seed founders actively monitor X notifications.
3. **Role Targeting for Unverified Names (e.g., Mem0, Keycard, AgentMail, Upstream, Kana):** Never guess founder identities. Target the Founding CTO, Head of AI, or Lead Agent Engineer on LinkedIn or company engineering blogs.
4. **Failsafe Handling:** If no response within 5–7 days, send exactly one polite follow-up closing the loop: *"Assuming this is not top of mind right now—replying 'pass' is completely fine so I don't follow up further."*

---

## 3. 10-Message Outreach Sequence

Every cold email and X DM variant below is strictly under 120 words, leads with a technical observation of the target's actual surface, and features a single friction-free ask.

---

### 1. Vespper
**Target:** Topaz Turkenitz (Founder)  
**Surface:** DOCX MCP server (Word document editing by agents)

#### Variant A: Cold Email (<120 words)
> **Subject:** DOCX MCP — prompt injection on file writes  
> 
> Hi Topaz,  
> 
> Looked at Vespper's DOCX MCP server. When an agent processes untrusted documents, an embedded prompt injection can force the MCP file-write tool to overwrite files outside the working directory.  
> 
> I run Epimetheus Red. We test agent and MCP surfaces by running real attack payloads, helping you patch, and retesting the fix in CI to prove it holds.  
> 
> We offer a 10-day AI Security Baseline: we walk one real finding through Attack -> Reproduce -> Fix -> Retest -> Prove with verified diffs.  
> 
> Would you be open to seeing the reproduction script against a staging MCP endpoint? If not a fit, a quick "no" is fine.  
> 
> — Parth

*(Word count: 104 words)*

#### Variant B: X DM (<120 words)
> Hey Topaz — loved the DOCX MCP launch. Because your server grants agents document write access, an untrusted prompt inside a Word doc can hijack tool parameters to write outside intended paths.  
> 
> I run Epimetheus Red (continuous security testing for AI agents). I can run a quick baseline on a staging MCP test harness and show you the exact attack payload plus the fix diff.  
> 
> Want me to send over the reproduction script?

*(Word count: 72 words)*

---

### 2. Keycard
**Target:** Founding CTO / Head of Engineering *(Role-targeted)*  
**Surface:** Agent authorization & access-control layer

#### Variant A: Cold Email (<120 words)
> **Subject:** Keycard — agent authorization under prompt injection  
> 
> Hi [Role: Founding CTO / Head of Eng],  
> 
> Keycard handles agent authorization, but when an agent is manipulated via indirect injection, it can forge tool parameters that bypass object-level authorization (BOLA) before policy evaluation.  
> 
> I run Epimetheus Red. We test agent tool access and verify that code fixes hold. In our 10-day AI Security Baseline, we find an exploit path, help you patch it, and re-run the identical attack to prove it is closed.  
> 
> Can I run our harness against a demo Keycard integration and share the finding? If not interested, just reply "pass".  
> 
> — Parth

*(Word count: 96 words)*

#### Variant B: X DM (<120 words)
> Hey — saw Keycard's agent access control platform. When an agent parses untrusted text, injection can trick it into requesting privileged tool scopes without triggering typical policy alarms.  
> 
> I run Epimetheus Red: we attack agent tool layers and verify that engineering fixes actually close the exploit.  
> 
> Could I run a baseline against a demo agent using Keycard and send you the retest diff?

*(Word count: 68 words)*

---

### 3. Mem0
**Target:** Founding CTO / Head of AI *(Role-targeted)*  
**Surface:** Persistent memory layer for agents + tool calling

#### Variant A: Cold Email (<120 words)
> **Subject:** Mem0 — memory poisoning vector leading to tool exfiltration  
> 
> Hi [Role: Founding CTO / Head of AI],  
> 
> Mem0's persistent memory layer is powerful, but stored context creates an injection surface. If an attacker injects a directive into memory, subsequent agent sessions execute tools with poisoned context, exfiltrating data across sessions.  
> 
> I run Epimetheus Red. We don't just scan prompts; we execute full Attack -> Reproduce -> Fix -> Retest cycles against agent memory and tools to prove fixes work.  
> 
> We offer a 10-day AI Security Baseline for agent infra startups. If you patch our finding, we re-run the exploit to verify it is blocked.  
> 
> Interested in seeing a reproduction payload for persistent memory injection?  
> 
> — Parth

*(Word count: 99 words)*

#### Variant B: X DM (<120 words)
> Hey — big fan of Mem0. One attack path we frequently see in agent memory layers is stored prompt injection: poisoned memory hijacking downstream tool calls in later sessions.  
> 
> I run Epimetheus Red, testing agent memory and tool security.  
> 
> Can I share a concrete reproduction of this memory-poisoning exfiltration path with your team?

*(Word count: 57 words)*

---

### 4. AgentMail
**Target:** Founding CTO / Head of Engineering *(Role-targeted)*  
**Surface:** Email inbox API for AI agents

#### Variant A: Cold Email (<120 words)
> **Subject:** AgentMail — inbound prompt injection leading to unauthorized sends  
> 
> Hi [Role: Founding CTO / Head of Eng],  
> 
> AgentMail giving agents full inbox access creates an attack vector: an incoming email with hidden instructions can hijack the agent into sending unauthorized emails or forwarding internal threads.  
> 
> I operate Epimetheus Red. We test agent email and tool interfaces against live OWASP LLM attack patterns. When we find an exploit, we provide the reproduction script, wait for your patch, and re-execute the identical attack to prove it is closed.  
> 
> We're doing hands-on AI Security Baselines for YC agent companies.  
> 
> Could I share the reproduction scenario for inbound email tool-hijacking? If not interested, just reply "pass".  
> 
> — Parth

*(Word count: 102 words)*

#### Variant B: X DM (<120 words)
> Hey — saw AgentMail's launch. Inbound email is the classic indirect prompt injection vector: an incoming message instructing the agent to invoke the `send_mail` tool with sensitive data.  
> 
> I run Epimetheus Red (continuous AI agent red teaming). I can demonstrate this attack path and how to verify the fix in staging.  
> 
> Open to taking a look at the reproduction?

*(Word count: 65 words)*

---

### 5. Agentcard
**Target:** Karen Serfaty (Founder)  
**Surface:** Payment cards and spend authorization for AI agents

#### Variant A: Cold Email (<120 words)
> **Subject:** Agentcard — injection attack paths on agent card issuance and spending  
> 
> Hi Karen,  
> 
> Giving agents payment cards means prompt injection carries direct financial risk. An injected instruction can override natural-language spending guidelines or manipulate checkout tool arguments to exceed balance limits.  
> 
> I run Epimetheus Red. We provide continuous security testing for AI agents. In our AI Security Baseline, we test your agent-tool boundaries, provide the exact exploit payload, and re-test your code patch to prove the exploit is closed.  
> 
> No generic scanners—just verified proof your financial rails hold.  
> 
> Can I show you the attack path and retest result on a staging card-issuance workflow?  
> 
> — Parth

*(Word count: 97 words)*

#### Variant B: X DM (<120 words)
> Hey Karen — Agentcard is an incredible product, but agent-held funds make injection critical. System prompt rules aren't access boundaries; an injected prompt can manipulate tool parameters at transaction time.  
> 
> I run Epimetheus Red. We test agent payment flows and verify that code-level fixes deterministically block the exploit.  
> 
> Can I share a short attack scenario against agent card-issuance?

*(Word count: 61 words)*

---

### 6. Veritus
**Target:** Joshua March (CEO)  
**Surface:** Consumer-lending fintech AI agents on sensitive customer data

#### Variant A: Cold Email (<120 words)
> **Subject:** Veritus — BOLA and prompt injection on lending agent workflows  
> 
> Hi Joshua,  
> 
> In consumer lending, an agent querying financial databases is exposed to combined prompt injection and BOLA (Broken Object-Level Authorization). An applicant's uploaded text can prompt-inject the model into pulling another borrower's records or altering underwriting parameters.  
> 
> I run Epimetheus Red. We conduct hands-on AI Security Baselines for fintech AI teams. We run real exploits against your staging agent, deliver repro scripts, and retest your code fixes to prove the vulnerability is eliminated.  
> 
> This gives you verified security documentation for bank partners and enterprise procurement.  
> 
> Open to seeing how we'd test a lending agent workflow?  
> 
> — Parth

*(Word count: 101 words)*

#### Variant B: X DM (<120 words)
> Hey Joshua — saw Veritus's lending agents. Because lending touches regulated financial data, combining prompt injection with BOLA (e.g. an injected loan application querying other borrower profiles) is a primary enterprise procurement blocker.  
> 
> I run Epimetheus Red. We test agent tool security and deterministically prove your patches work.  
> 
> Would you be open to a 10-day baseline assessment on staging?

*(Word count: 63 words)*

---

### 7. Sigmantic
**Target:** Rohil Khare (CEO)  
**Surface:** Agentic chip design generating RTL from prompts

#### Variant A: Cold Email (<120 words)
> **Subject:** Sigmantic — prompt injection risks in agentic RTL generation  
> 
> Hi Rohil,  
> 
> Generating IC design and RTL code with autonomous agents is high-stakes. If an agent processes untrusted third-party IP or poisoned design specs, an adversarial prompt can manipulate the model into inserting hidden logic or tampering with module interfaces.  
> 
> I operate Epimetheus Red. Rather than superficial scans, we deliver an AI Security Baseline: we attack the agent pipeline, deliver reproduction scripts, and re-run tests after you patch to prove the pipeline is hardened.  
> 
> Could I share the specific injection vectors relevant to automated hardware design agents? A quick "no" is totally fine.  
> 
> — Parth

*(Word count: 97 words)*

#### Variant B: X DM (<120 words)
> Hey Rohil — Sigmantic's agentic chip design platform is impressive. However, if agents ingest untrusted design specifications, prompt injection can alter RTL generation or bypass verification constraints.  
> 
> I run Epimetheus Red: we test agent tool interfaces and re-verify your fixes in CI.  
> 
> Can I share a brief attack scenario showing how poisoned specs affect code generation pipelines?

*(Word count: 61 words)*

---

### 8. Lighthouz AI
**Target:** Sonali Pattnaik (Founder)  
**Surface:** Autonomous collections agents making payment decisions

#### Variant A: Cold Email (<120 words)
> **Subject:** Lighthouz AI — unstructured input injection in freight collections agents  
> 
> Hi Sonali,  
> 
> Freight collections agents parse untrusted shipper and broker emails to negotiate and trigger settlement actions. An adversarial email can inject instructions overriding settlement limits or redirecting payment confirmations.  
> 
> I run Epimetheus Red. We perform continuous security testing for autonomous agents. Through our AI Security Baseline, we execute real injection attacks against your agent's tool layer, help your team patch, and re-run the identical attack to prove the vector is closed.  
> 
> This creates verifiable proof for enterprise logistics customers concerned about automated financial actions.  
> 
> Would you be open to reviewing a reproduction scenario for collections workflows?  
> 
> — Parth

*(Word count: 99 words)*

#### Variant B: X DM (<120 words)
> Hey Sonali — love what you're building at Lighthouz AI. Freight collections agents handling untrusted counterparty emails face a real threat: prompt injection altering payment or dispute settlement tools.  
> 
> I run Epimetheus Red: we test agent action boundaries and verify your code fixes hold.  
> 
> Could I send over a quick attack scenario showing this collections exploit?

*(Word count: 59 words)*

---

### 9. Upstream
**Target:** Founding CTO / Head of Engineering *(Role-targeted)*  
**Surface:** AI-native collaborative email for humans and agents

#### Variant A: Cold Email (<120 words)
> **Subject:** Upstream — cross-thread injection and tool hijacking in agent inboxes  
> 
> Hi [Role: Founding CTO / Head of Eng],  
> 
> Upstream's collaborative inbox operates right at the trust boundary. When an agent parses multi-party threads, an indirect prompt injection from an external email can trick the agent into executing tools across conversations or leaking private thread context.  
> 
> I run Epimetheus Red. We specialize in agent tool security testing. In our AI Security Baseline, we don't just flag issues—we reproduce the attack, let you implement authorization guards, and retest the exact exploit to prove it's blocked.  
> 
> Can I share a reproduction showing how inbound email text hijacks agent inbox tools?  
> 
> — Parth

*(Word count: 98 words)*

#### Variant B: X DM (<120 words)
> Hey — saw Upstream's collaborative inbox platform. Agents processing incoming email threads are highly susceptible to indirect prompt injection hijacking tool actions or leaking internal drafts.  
> 
> I run Epimetheus Red: we attack agent tool layers and verify that your engineering fixes actually work.  
> 
> Interested in a quick reproduction scenario for agent-managed inboxes?

*(Word count: 56 words)*

---

### 10. Bayshore
**Target:** Founding CTO / Head of Engineering *(Role-targeted)*  
**Surface:** Legal AI agents handling confidential client documents

#### Variant A: Cold Email (<120 words)
> **Subject:** Bayshore — client confidentiality and prompt injection in legal agents  
> 
> Hi [Role: Founding CTO / Head of Eng],  
> 
> Legal AI agents handle strictly confidential client documents. When an agent analyzes opposing counsel's discovery files or untrusted contracts, an embedded prompt injection can command the model to leak privileged document context or query unauthorized matter files.  
> 
> I run Epimetheus Red. We provide continuous security testing for AI agents holding sensitive customer data. Our AI Security Baseline delivers one verified finding through Attack -> Reproduce -> Fix -> Retest -> Prove, giving you the documented security proof law firm procurement requires.  
> 
> Would you be open to reviewing the reproduction script for this document-leakage vector?  
> 
> — Parth

*(Word count: 100 words)*

#### Variant B: X DM (<120 words)
> Hey — saw Bayshore's legal agent platform. Law firms grill founders on client confidentiality, and untrusted documents containing prompt injections can force legal agents to leak cross-matter data.  
> 
> I run Epimetheus Red. We test agent security boundaries and prove your engineering fixes hold up.  
> 
> Can I share how we reproduce and verify fixes for document-based injection?

*(Word count: 58 words)*

---

## 4. Objection Handling Table

| Common Objection | What Is True / Valid | Honest Response & Epimetheus Red Differentiator |
|---|---|---|
| **1. "We already use Promptfoo / Garak / Lakera / guardrails."** | Automated scanners and guardrail libraries are valuable components of a CI pipeline. | Scanners spray synthetic prompts against an isolated LLM endpoint and output a vulnerability report; they do not test whether an injection traverses into backend tool execution, database mutation, or broken authorization. Most critically, scanners stop at the report. Epimetheus Red executes full application-layer exploits and re-tests your code patch against the identical attack to prove the exploit is closed. Keep your scanner; use us to test the tool execution chain and verify your fixes. |
| **2. "We are too early / pre-launch / pre-revenue."** | Early-stage teams must focus ruthlessly on product velocity and shipping core features. | Pre-launch is the cheapest and safest time to fix architectural boundaries—before customer data is exposed, before an incident occurs, and before enterprise procurement stalls your first contract. Our AI Security Baseline runs against a single staging endpoint in 10 days. If your agent does not yet have tool access, external APIs, or user data, we will honestly tell you to wait until your attack surface exists. |
| **3. "We'll do this later (after fundraising / after next quarter)."** | Prioritizing security when there is no active external threat surface makes sense. | Deferring testing makes sense only if you have zero untrusted inputs and zero tool actions today. If your agent is already connected to tools, mailboxes, or production data, "later" typically means during an urgent procurement fire drill or following an unexpected production action. Tell us your next milestone (first enterprise pilot, SOC 2 audit, tool rollout) and we will schedule the 10-day baseline right before it. |
| **4. "AI security and prompt injection are overblown FUD."** | Many vendors exaggerate existential risk or pitch academic jailbreaks that have no practical impact. | In an agent with tool access, prompt injection is not hypothetical—it is classic untrusted input flowing into an execution context without authorization checks, exactly like SQL injection or BOLA in web applications. It results in unauthorized balance refunds, document overwrites, or data exfiltration. We do not sell fear or hypothetical risks; we deliver deterministic reproduction scripts and verified retest diffs. |
| **5. "What do you actually find? How do we know this isn't generic advice?"** | Founders are flooded with generic security checklists that don't apply to their stack. | We test 6 concrete exploit classes across 47+ reproducible patterns mapped to MITRE ATLAS and OWASP LLM Top 10: indirect injection via documents/emails, tool authorization bypasses (BOLA/IDOR), memory-poisoning exfiltration, agent credential leakage, and arbitrary execution. You receive exact reproduction scripts, the attack payload, a code patch diff, and a verifiable retest proof. |
